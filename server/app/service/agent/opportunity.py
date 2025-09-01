import typing as t
import json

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
    
    def __init__(self, model: t.Optional[str] = None, chunk_size: int = 5):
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
            
            # Make the API call
            response = await self.llm.chat_completion(
                messages=[
                    {
                        "role": "system",
                        "content": SYSTEM_PROMPT.format(available_key_skills=AVAILABLE_KEY_SKILLS)
                    },
                    {
                        "role": "user",
                        "content": PROMPT.format(opportunities=json.dumps(opportunities, indent=2, default=default_encoder))
                    }
                ],
                temperature=0.2,
                frequency_penalty=0.1,
                response_format={
                    "type": "json_object",
                }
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
            response_content (str): Raw response content from LLM
            
        Returns:
            Optional[List[OpportunitySchema]]: Parsed and validated opportunities
            
        Raises:
            json.JSONDecodeError: If response cannot be parsed as JSON
            ValueError: If response format is invalid
        """
        try:
            json_response = json.loads(response_content)
            logger.debug(f"Received response from LLM: {json_response}")

            # Extract opportunities list from response
            opportunities_list = self._extract_opportunities_list(json_response)
            
            # Process each opportunity
            return self._process_opportunities_list(opportunities_list)
            
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON response from LLM: {e}")
            raise
            
    def _extract_opportunities_list(self, json_response: t.Union[dict, list]) -> list:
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
            
    def _process_opportunities_list(self, opportunities_list: list) -> t.Optional[t.List[OpportunitySchema]]:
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
        Process opportunities in chunks for large datasets.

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
            
        results: t.List[OpportunitySchema] = []

        # Calculate the total number of chunks needed to process all opportunities.
        # The formula works as follows:
        # - len(opportunities): total number of items to process.
        # - self.chunk_size: how many items go in each chunk.
        # - Adding (self.chunk_size - 1) before integer division ensures that
        #   if there is a remainder (i.e., the last chunk is not full), it still counts as a full chunk.
        #   For example, if you have 11 items and a chunk size of 5:
        #   (11 + 5 - 1) // 5 = (15) // 5 = 3, so you get 3 chunks (5, 5, and 1 item).
        total_chunks = (len(opportunities) + self.chunk_size - 1) // self.chunk_size

        logger.info(f"Processing {len(opportunities)} opportunities in {total_chunks} chunks of size {self.chunk_size}")

        for i in range(0, len(opportunities), self.chunk_size):
            chunk = opportunities[i:i + self.chunk_size]
            chunk_number = i // self.chunk_size + 1
            
            try:
                logger.debug(f"Processing chunk {chunk_number}/{total_chunks}")
                chunk_result = await self.process_opportunities(chunk)
                
                if chunk_result:
                    results.extend(chunk_result)
                    
            except Exception as e:
                logger.error(f"Error processing chunk {chunk_number}: {e}")
                # Continue processing other chunks instead of failing completely
                continue

        if not results:
            logger.warning("No opportunities found after processing all chunks")
            return None

        logger.info(f"Completed processing all chunks. Total processed opportunities: {len(results)}")
        return results

