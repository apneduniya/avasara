import typing as t
import json
import asyncio

from app.static.prompts.opportunity import SYSTEM_PROMPT, PROMPT
from app.schemas.opportunity import OpportunitySchema
from app.helpers.verify.verify_opportunity_data import verify_and_format_opportunity_fields
from app.static.key_skills import AVAILABLE_KEY_SKILLS
from app.core.logging import logger
from app.config.settings import config
from app.service.core.llm import LLM
from app.static.default import DEFAULT_LLM_MODEL
from app.helpers.json import default_encoder


class OpportunityProcessor:
    """
    Service class for processing opportunities.
    """
    
    def __init__(self, model: t.Optional[str] = None, chunk_size: int = 15):
        """
        Initialize the OpportunityAgentService.
        
        Args:
            model (Optional[str]): LLM model to use. Defaults to DEFAULT_LLM_MODEL.
            chunk_size (int): Default chunk size for batch processing. Defaults to 5.
        """
        self.model = model or DEFAULT_LLM_MODEL
        self.chunk_size = chunk_size
        self.llm = LLM(model=self.model)

        logger.info(f"Initialized OpportunityAgentService with model: {self.model}")

    async def process_opportunities(self, opportunities: t.List[t.Dict]) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Process opportunities asynchronously through the LLM.

        Args:
            opportunities (List[Dict]): List of opportunity dictionaries containing details like title,
                reward amount, deadline etc.

        Returns:
            Optional[List[OpportunitySchema]]: Processed opportunities as OpportunitySchema instances
            
        Raises:
            json.JSONDecodeError: If LLM response cannot be parsed as JSON
            KeyError: If required keys are missing from opportunities
            ValueError: If LLM response format is invalid
        """
        if not opportunities:
            logger.warning("No opportunities provided for processing")
            return None
            
        try:
            logger.info(f"Processing {len(opportunities)} opportunities through {self.model} LLM")
            
            # Make the API call with optimized parameters for speed
            response = await self.llm.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT.format(available_key_skills=AVAILABLE_KEY_SKILLS)
                    },
                    {
                        "role": "user",
                        "content": PROMPT.format(opportunities=json.dumps(opportunities, default=default_encoder))
                    }
                ],
                temperature=0.1,  # Lower temperature for faster, more consistent responses
                max_tokens=2048,  # Limit tokens for faster processing
            )

            # Parse and validate the JSON response
            return self._parse_llm_response(response.content)

        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON response from LLM: {e}")
            raise
        except KeyError as e:
            logger.error(f"Missing key in opportunities: {e}")
            raise
        except Exception as e:
            logger.error(f"Unexpected error processing opportunities: {e}")
            raise

    def _parse_llm_response(self, response_content: str) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Parse and validate LLM response content.
        
        Args:
            response_content (str): Raw response content from LLM (may include markdown code blocks)
            
        Returns:
            Optional[List[OpportunitySchema]]: Parsed and validated opportunities
            
        Raises:
            json.JSONDecodeError: If response cannot be parsed as JSON
            ValueError: If response format is invalid
        """
        try:
            # Extract JSON from markdown code blocks if present
            cleaned_content = self._extract_json_from_markdown(response_content)
            logger.debug(f"Cleaned response content: {cleaned_content[:200]}...")
            
            json_response = json.loads(cleaned_content)
            logger.debug(f"Received response from LLM: {json_response}")

            # Extract opportunities list from response
            opportunities_list = self._extract_opportunities_list(json_response)
            
            # Process each opportunity
            return self._process_opportunities_list(opportunities_list)
            
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON response from LLM: {e}")
            raise
            
    def _extract_json_from_markdown(self, content: str) -> str:
        """
        Extract JSON content from markdown code blocks if present.
        
        Args:
            content (str): Raw content that may contain markdown code blocks
            
        Returns:
            str: Cleaned JSON string without markdown markers
        """
        content = content.strip()
        
        if content.startswith("```"):
            first_newline = content.find("\n")
            if first_newline != -1:
                content = content[first_newline + 1:]
            
            if content.rstrip().endswith("```"):
                content = content.rstrip()[:-3]
            
            content = content.strip()
        
        return content
            
    def _extract_opportunities_list(self, json_response: t.Union[dict, list, any]) -> list:
        """
        Extract opportunities list from JSON response.
        
        Args:
            json_response: Parsed JSON response from LLM
            
        Returns:
            list: List of opportunity dictionaries
            
        Raises:
            ValueError: If response format is invalid
        """
        if isinstance(json_response, dict):
            if json_response.get("opportunities"):
                return json_response["opportunities"]
            else:
                logger.error(f"Invalid response format from LLM: {type(json_response)}")
                raise ValueError("Response must be a dictionary with 'opportunities' key")
        elif isinstance(json_response, list):
            return json_response
        else:
            logger.error(f"Invalid response format from LLM: {type(json_response)}")
            raise ValueError("Response must be a list or dictionary")
            
    def _process_opportunities_list(self, opportunities_list: t.List[t.Dict]) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Process and validate list of opportunity dictionaries.
        
        Args:
            opportunities_list: List of opportunity dictionaries
            
        Returns:
            Optional[List[OpportunitySchema]]: Validated opportunity schemas
        """
        processed_opportunities: t.List[OpportunitySchema] = []
        
        for opp in opportunities_list:
            try:
                opportunity: t.Optional[OpportunitySchema] = verify_and_format_opportunity_fields(opp)
                if opportunity:
                    processed_opportunities.append(opportunity)
            except Exception as e:
                logger.error(f"Error processing opportunity: {e}")
                continue

        if not processed_opportunities:
            logger.warning("No valid opportunities found after processing")
            return None
            
        logger.info(f"Successfully processed {len(processed_opportunities)} opportunities")
        return processed_opportunities

    async def process_opportunities_by_chunk(self, opportunities: t.List[t.Dict]) -> t.Optional[t.List[OpportunitySchema]]:
        """
        Process opportunities in chunks for large datasets using parallel processing.

        Args:
            opportunities (List[Dict]): List of opportunity dictionaries containing details like title,
                reward amount, deadline etc.

        Returns:
            Optional[List[OpportunitySchema]]: Processed opportunities as OpportunitySchema instances
            
        Raises:
            ValueError: If chunk_size is less than 1
        """
        if not opportunities:
            logger.warning("No opportunities provided for chunk processing")
            return None
        
        if self.chunk_size < 1:
            raise ValueError("Chunk size must be at least 1")
            
        # Calculate the total number of chunks needed to process all opportunities.
        total_chunks = (len(opportunities) + self.chunk_size - 1) // self.chunk_size

        logger.info(f"Processing {len(opportunities)} opportunities in {total_chunks} chunks of size {self.chunk_size} using parallel processing")

        # Create tasks for all chunks to process them in parallel
        tasks = []
        for i in range(0, len(opportunities), self.chunk_size):
            chunk = opportunities[i:i + self.chunk_size]
            chunk_number = i // self.chunk_size + 1
            logger.debug(f"Creating task for chunk {chunk_number}/{total_chunks}")
            tasks.append(self.process_opportunities(chunk))

        # Process all chunks in parallel using asyncio.gather
        try:
            chunk_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect results and handle any exceptions
            results: t.List[OpportunitySchema] = []
            for i, chunk_result in enumerate(chunk_results):
                if isinstance(chunk_result, Exception):
                    logger.error(f"Error processing chunk {i + 1}: {chunk_result}")
                    continue
                elif chunk_result:
                    results.extend(chunk_result)

            if not results:
                logger.warning("No opportunities found after processing all chunks")
                return None

            logger.info(f"Completed processing all chunks in parallel. Total processed opportunities: {len(results)}")
            return results
            
        except Exception as e:
            logger.error(f"Error in parallel processing: {e}")
            raise

