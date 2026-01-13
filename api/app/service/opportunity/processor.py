from typing import cast, Optional, List, Dict, Union, Any
import json
import asyncio

from shared.constants.prompts import SYSTEM_PROMPT, PROMPT
from shared.schemas.opportunity import OpportunitySchema
from app.helpers.verify.verify_opportunity_data import verify_and_format_opportunity_fields
from shared.constants.skills import AVAILABLE_KEY_SKILLS
from app.core.logging import logger
from infra.config import config
from app.service.core.llm import LLM
from shared.constants.llm import DEFAULT_LLM_MODEL
from app.type_defs.llm import LLMModel
from app.helpers.json import default_encoder


class OpportunityProcessor:
    """
    Service class for processing opportunities with rate limit protection.
    """
    
    def __init__(self, model: Optional[LLMModel] = None, chunk_size: int = 10, max_concurrent_requests: int = 2):
        """
        Initialize the OpportunityAgentService.
        
        Args:
            model (Optional[str]): LLM model to use. Defaults to DEFAULT_LLM_MODEL.
            chunk_size (int): Default chunk size for batch processing. Defaults to 10 (reduced for rate limit safety).
            max_concurrent_requests (int): Maximum number of concurrent LLM requests. Defaults to 2.
        """
        self.model = model or DEFAULT_LLM_MODEL
        self.chunk_size = chunk_size
        self.max_concurrent_requests = max_concurrent_requests
        self.llm = LLM(model=self.model)
        
        # Semaphore to limit concurrent API requests
        self._semaphore = asyncio.Semaphore(max_concurrent_requests)

        logger.info(
            f"📊 OpportunityProcessor Initialized | Model: {self.model} | "
            f"Chunk size: {chunk_size} opps/batch | Max concurrent: {max_concurrent_requests} requests | "
            f"Rate limit protection: Active"
        )

    async def process_opportunities(self, opportunities: List[Dict]) -> Optional[List[OpportunitySchema]]:
        """
        Process opportunities asynchronously through the LLM with rate limit protection.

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
        
        # Use semaphore to limit concurrent requests
        async with self._semaphore:
            try:
                logger.info(
                    f"🔄 Processing Batch | Opportunities: {len(opportunities)} | "
                    f"Model: {self.model} | Semaphore: Acquired"
                )
                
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
                    max_tokens=4096,  # Limit tokens for faster processing
                )

                # Parse and validate the JSON response
                return self._parse_llm_response(response.content)

            except json.JSONDecodeError as e:
                logger.error(
                    f"❌ JSON Parse Error | Model: {self.model} | "
                    f"Batch size: {len(opportunities)} | Error: {str(e)[:200]} | "
                    f"Action: Check LLM response format"
                )
                raise
            except KeyError as e:
                logger.error(
                    f"❌ Missing Key Error | Model: {self.model} | "
                    f"Missing field: {e} | Batch size: {len(opportunities)}"
                )
                raise
            except Exception as e:
                error_type = type(e).__name__
                logger.error(
                    f"❌ Batch Processing Error | Model: {self.model} | "
                    f"Batch size: {len(opportunities)} | Error type: {error_type} | "
                    f"Details: {str(e)[:300]}"
                )
                raise

    def _parse_llm_response(self, response_content: str) -> Optional[List[OpportunitySchema]]:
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
            
    def _extract_opportunities_list(self, json_response: Union[dict, list, Any]) -> list:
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
            
    def _process_opportunities_list(self, opportunities_list: List[Dict]) -> Optional[List[OpportunitySchema]]:
        """
        Process and validate list of opportunity dictionaries.
        
        Args:
            opportunities_list: List of opportunity dictionaries
            
        Returns:
            Optional[List[OpportunitySchema]]: Validated opportunity schemas
        """
        processed_opportunities: List[OpportunitySchema] = []
        
        for opp in opportunities_list:
            try:
                opportunity: Optional[OpportunitySchema] = verify_and_format_opportunity_fields(opp)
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

    async def process_opportunities_by_chunk(self, opportunities: List[Dict]) -> Optional[List[OpportunitySchema]]:
        """
        Process opportunities in chunks for large datasets with rate limit protection.
        Uses controlled parallelism via semaphore to avoid overwhelming the API.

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

        logger.info(
            f"📦 Starting Chunked Processing | Total opportunities: {len(opportunities)} | "
            f"Chunks: {total_chunks} | Chunk size: {self.chunk_size} opps/chunk | "
            f"Max concurrent: {self.max_concurrent_requests} requests | "
            f"Estimated time: ~{(total_chunks * 5) // self.max_concurrent_requests}-{(total_chunks * 10) // self.max_concurrent_requests}s"
        )

        # Create tasks for all chunks - semaphore will limit actual concurrency
        tasks = []
        for i in range(0, len(opportunities), self.chunk_size):
            chunk = opportunities[i:i + self.chunk_size]
            chunk_number = i // self.chunk_size + 1
            logger.debug(f"Creating task for chunk {chunk_number}/{total_chunks}")
            tasks.append(self.process_opportunities(chunk))

        # Process chunks with controlled parallelism using asyncio.gather
        # The semaphore in process_opportunities limits actual concurrent requests
        try:
            chunk_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Collect results and handle any exceptions
            results: List[OpportunitySchema] = []
            failed_chunks = 0
            for i, chunk_result in enumerate(chunk_results):
                if isinstance(chunk_result, Exception):
                    failed_chunks += 1
                    error_type = type(chunk_result).__name__
                    logger.error(
                        f"❌ Chunk Failed | Chunk: {i + 1}/{total_chunks} | "
                        f"Error: {error_type} | Details: {str(chunk_result)[:200]}"
                    )
                    continue
                elif chunk_result:
                    results.extend(cast(List[OpportunitySchema], chunk_result))
                    logger.debug(
                        f"✅ Chunk Success | Chunk: {i + 1}/{total_chunks} | "
                        f"Processed: {len(cast(List[OpportunitySchema], chunk_result))} opportunities"
                    )

            if not results:
                logger.warning(
                    f"⚠️  No Results | All {total_chunks} chunks failed or returned empty | "
                    f"Failed chunks: {failed_chunks}/{total_chunks}"
                )
                return None

            success_rate = ((total_chunks - failed_chunks) / total_chunks) * 100
            logger.info(
                f"✅ Chunked Processing Complete | Total processed: {len(results)} opportunities | "
                f"Success rate: {success_rate:.1f}% ({total_chunks - failed_chunks}/{total_chunks} chunks) | "
                f"Failed chunks: {failed_chunks}"
            )
            return results
            
        except Exception as e:
            error_type = type(e).__name__
            logger.error(
                f"❌ Fatal Error in Chunked Processing | Error type: {error_type} | "
                f"Details: {str(e)[:300]} | Chunks attempted: {total_chunks}"
            )
            raise

