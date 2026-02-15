import typing as t
import json
import asyncio

from shared.constants.prompts import (
    BASE_EXTRACTION_SYSTEM_PROMPT, 
    BASE_EXTRACTION_PROMPT,
    TYPE_SPECIFIC_SYSTEM_PROMPT,
    TYPE_SPECIFIC_PROMPT
)
from shared.schemas.opportunity import (
    OpportunitySchema,
    JobDetails,
    InternshipDetails,
    FreelanceDetails,
    HackathonDetails,
    ScholarshipDetails,
    FellowshipDetails,
    GrantDetails,
    EventDetails,
    OtherDetails
)

from app.helpers.verify.verify_opportunity_data import verify_and_format_opportunity_fields
from shared.constants.skills import AVAILABLE_KEY_SKILLS
from app.core.logging import logger
from infra.config import config
from app.core.llm import LLM
from shared.constants.llm import DEFAULT_LLM_MODEL
from app.helpers.json import default_encoder
from app.type_defs.llm import LLMModelType


class OpportunityProcessor:
    """
    Service class for processing opportunities with two-phase extraction.
    """
    
    def __init__(self, model: t.Optional[LLMModelType] = None, chunk_size: int = 10, max_concurrent_requests: int = 2):
        self.model = model or DEFAULT_LLM_MODEL
        self.chunk_size = chunk_size
        self.max_concurrent_requests = max_concurrent_requests
        self.llm = LLM(model=self.model)
        self._semaphore = asyncio.Semaphore(max_concurrent_requests)
        self.total_tokens_consumed = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

        logger.info(
            f"📊 OpportunityProcessor Initialized | Model: {self.model} | "
            f"Chunk size: {chunk_size} opps/batch | Max concurrent: {max_concurrent_requests} requests"
        )

        self.type_schemas = {
            "job": JobDetails.model_json_schema(),
            "internship": InternshipDetails.model_json_schema(),
            "freelance": FreelanceDetails.model_json_schema(),
            "hackathon": HackathonDetails.model_json_schema(),
            "scholarship": ScholarshipDetails.model_json_schema(),
            "fellowship": FellowshipDetails.model_json_schema(),
            "grant": GrantDetails.model_json_schema(),
            "events": EventDetails.model_json_schema(),
            "other": OtherDetails.model_json_schema(),
        }

    async def process_opportunities(self, opportunities: t.List[t.Dict]) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Process opportunities using two-phase extraction with strict guardrails and token optimization.
        """
        if not opportunities:
            logger.warning("No opportunities provided for processing")
            return None
        
        async with self._semaphore:
            try:
                logger.info(
                    f"🔄 Processing Batch | Opportunities: {len(opportunities)} | "
                    f"Model: {self.model} | Semaphore: Acquired"
                )
                # Phase 1: Base Extraction
                base_response = await self.llm.chat_completion(
                    messages=[
                        {"role": "system", "content": BASE_EXTRACTION_SYSTEM_PROMPT.format(available_key_skills=AVAILABLE_KEY_SKILLS)},
                        {"role": "user", "content": BASE_EXTRACTION_PROMPT.format(opportunities=json.dumps(opportunities, default=default_encoder))}
                    ],
                    temperature=0.1,
                    max_tokens=8192,
                )
                
                if base_response.tokens_used:
                    self.total_tokens_consumed += base_response.tokens_used
                if base_response.input_tokens:
                    self.total_input_tokens += base_response.input_tokens
                if base_response.output_tokens:
                    self.total_output_tokens += base_response.output_tokens
                
                base_results = self._parse_llm_response(base_response.content)
                if not base_results:
                    return None

                # Phase 2: Type-Specific Extraction (Optimized)
                final_opportunities = []
                for result in base_results:
                    idx = result.get("index")
                    base_opp = result.get("base_data")
                    
                    if idx is None or not base_opp:
                        continue
                        
                    original_content = opportunities[idx] if idx < len(opportunities) else None
                    if not original_content:
                        continue
                    
                    # Extract details only if type is specific enough
                    opp_type = base_opp.get("opportunity_type", "other")
                    details = await self._extract_type_details(opp_type, original_content)
                    
                    # Merge and verify
                    base_opp.update({
                        "details": details,
                        "platform_name": original_content.get("platform_name") or base_opp.get("platform_name"),
                        "know_more_link": original_content.get("know_more_link") or original_content.get("link") or original_content.get("url") or base_opp.get("know_more_link"),
                        "platform_id": original_content.get("platform_id") or original_content.get("id") or base_opp.get("platform_id"),
                        "company_logo": original_content.get("company_logo") or original_content.get("logo") or base_opp.get("company_logo"),
                        "key_skills": base_opp.get("key_skills") or ["other"]
                    })

                    verified_opp = verify_and_format_opportunity_fields(base_opp)
                    if verified_opp:
                        final_opportunities.append(verified_opp)

                return final_opportunities

            except Exception as e:
                logger.error(f"Error in two-phase extraction: {e}", exc_info=True)
                raise

    async def _extract_type_details(self, opp_type: str, content: t.Dict) -> t.Optional[t.Dict]:
        """Extract type-specific details for an opportunity."""
        schema = self.type_schemas.get(opp_type, self.type_schemas["other"])
        
        try:
            response = await self.llm.chat_completion(
                messages=[
                    {
                        "role": "system", 
                        "content": TYPE_SPECIFIC_SYSTEM_PROMPT.format(
                            opportunity_type=opp_type,
                            schema_description=json.dumps(schema)
                        )
                    },
                    {
                        "role": "user", 
                        "content": TYPE_SPECIFIC_PROMPT.format(content=json.dumps(content, default=default_encoder))
                    }
                ],
                temperature=0.0,
                max_tokens=2048,
            )
            
            cleaned_content = self._extract_json_from_markdown(response.content)
            if response.tokens_used:
                self.total_tokens_consumed += response.tokens_used
            if response.input_tokens:
                self.total_input_tokens += response.input_tokens
            if response.output_tokens:
                self.total_output_tokens += response.output_tokens
            return json.loads(cleaned_content)
        except Exception as e:
            logger.warning(f"Failed to extract type details for {opp_type}: {e}")
            return None

    def _parse_llm_response(self, response_content: str) -> t.Optional[t.List[t.Dict]]:
        """Parse LLM response into a list of dictionaries."""
        try:
            cleaned_content = self._extract_json_from_markdown(response_content)
            json_response = json.loads(cleaned_content)
            
            if isinstance(json_response, dict):
                if "opportunities" in json_response:
                    return json_response["opportunities"]
                return [json_response]
            elif isinstance(json_response, list):
                return json_response
            return None
        except Exception as e:
            logger.error(f"Error parsing LLM response: {e}")
            return None

    def _extract_json_from_markdown(self, content: str) -> str:
        content = content.strip()
        if content.startswith("```"):
            first_newline = content.find("\n")
            if first_newline != -1:
                content = content[first_newline + 1:]
            if content.rstrip().endswith("```"):
                content = content.rstrip()[:-3]
            content = content.strip()
        return content

    async def process_opportunities_by_chunk(self, opportunities: t.List[t.Dict]) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Process opportunities in chunks.
        """
        if not opportunities:
            return None
        
        # total_chunks = (len(opportunities) + self.chunk_size - 1) // self.chunk_size
        tasks = []
        for i in range(0, len(opportunities), self.chunk_size):
            chunk = opportunities[i:i + self.chunk_size]
            tasks.append(self.process_opportunities(chunk))

        chunk_results = await asyncio.gather(*tasks, return_exceptions=True)
        
        results = []
        for res in chunk_results:
            if isinstance(res, list):
                results.extend(res)
        
        return results if results else None
