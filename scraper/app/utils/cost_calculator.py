"""
Cost Calculator for LLM-based Opportunity Extraction

Calculates token usage and costs for the two-phase extraction pipeline.
"""

from typing import Dict, List
from dataclasses import dataclass


@dataclass
class TokenEstimate:
    """Token usage estimate for a single operation."""
    input_tokens: int
    output_tokens: int
    
    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class CostEstimate:
    """Cost estimate for LLM operations."""
    input_cost: float
    output_cost: float
    
    @property
    def total_cost(self) -> float:
        return self.input_cost + self.output_cost


class LLMCostCalculator:
    """
    Calculates token usage and costs for opportunity extraction.
    
    Based on:
    - GPT-4o pricing: $2.50/1M input tokens, $10.00/1M output tokens
    - Average opportunity content: ~2000 characters (~500 tokens)
    - System prompts: ~500 tokens (Phase 1), ~300 tokens (Phase 2)
    - Response sizes: ~300 tokens (Phase 1 per opp), ~200 tokens (Phase 2)
    """
    
    # GPT-4o Pricing (per 1M tokens)
    INPUT_PRICE_PER_MILLION = 2.50
    OUTPUT_PRICE_PER_MILLION = 10.00
    
    # Token estimates
    PHASE1_SYSTEM_PROMPT_TOKENS = 500
    PHASE1_USER_PROMPT_PER_OPP = 400  # Average opportunity content
    PHASE1_RESPONSE_PER_OPP = 300  # Base fields JSON
    
    PHASE2_SYSTEM_PROMPT_TOKENS = 300
    PHASE2_USER_PROMPT_PER_OPP = 400  # Full opportunity content
    PHASE2_RESPONSE_PER_OPP = 200  # Details JSON
    
    # Batching
    DEFAULT_CHUNK_SIZE = 10
    
    @classmethod
    def estimate_phase1_tokens(cls, num_opportunities: int, chunk_size: int | None = None) -> TokenEstimate:
        """
        Estimate tokens for Phase 1 (Base Extraction).
        
        Phase 1 processes opportunities in batches.
        """
        chunk_size = chunk_size or cls.DEFAULT_CHUNK_SIZE
        num_batches = (num_opportunities + chunk_size - 1) // chunk_size
        
        # Per batch calculation
        input_per_batch = (
            cls.PHASE1_SYSTEM_PROMPT_TOKENS +
            (cls.PHASE1_USER_PROMPT_PER_OPP * chunk_size)
        )
        output_per_batch = cls.PHASE1_RESPONSE_PER_OPP * chunk_size
        
        total_input = input_per_batch * num_batches
        total_output = output_per_batch * num_batches
        
        return TokenEstimate(
            input_tokens=total_input,
            output_tokens=total_output
        )
    
    @classmethod
    def estimate_phase2_tokens(cls, num_opportunities: int) -> TokenEstimate:
        """
        Estimate tokens for Phase 2 (Type-Specific Extraction).
        
        Phase 2 processes each opportunity individually.
        """
        input_per_opp = (
            cls.PHASE2_SYSTEM_PROMPT_TOKENS +
            cls.PHASE2_USER_PROMPT_PER_OPP
        )
        output_per_opp = cls.PHASE2_RESPONSE_PER_OPP
        
        total_input = input_per_opp * num_opportunities
        total_output = output_per_opp * num_opportunities
        
        return TokenEstimate(
            input_tokens=total_input,
            output_tokens=total_output
        )
    
    @classmethod
    def calculate_cost(cls, tokens: TokenEstimate) -> CostEstimate:
        """Calculate cost from token usage."""
        input_cost = (tokens.input_tokens / 1_000_000) * cls.INPUT_PRICE_PER_MILLION
        output_cost = (tokens.output_tokens / 1_000_000) * cls.OUTPUT_PRICE_PER_MILLION
        
        return CostEstimate(
            input_cost=input_cost,
            output_cost=output_cost
        )
    
    @classmethod
    def estimate_daily_cost(cls, opportunities_per_day: int, chunk_size: int | None = None) -> Dict:
        """
        Estimate daily cost for processing opportunities.
        
        Returns:
            Dictionary with detailed breakdown
        """
        chunk_size = chunk_size or cls.DEFAULT_CHUNK_SIZE
        
        # Phase 1 estimates
        phase1_tokens = cls.estimate_phase1_tokens(opportunities_per_day, chunk_size)
        phase1_cost = cls.calculate_cost(phase1_tokens)
        
        # Phase 2 estimates
        phase2_tokens = cls.estimate_phase2_tokens(opportunities_per_day)
        phase2_cost = cls.calculate_cost(phase2_tokens)
        
        # Totals
        total_tokens = TokenEstimate(
            input_tokens=phase1_tokens.input_tokens + phase2_tokens.input_tokens,
            output_tokens=phase1_tokens.output_tokens + phase2_tokens.output_tokens
        )
        total_cost = CostEstimate(
            input_cost=phase1_cost.input_cost + phase2_cost.input_cost,
            output_cost=phase1_cost.output_cost + phase2_cost.output_cost
        )
        
        return {
            "opportunities_per_day": opportunities_per_day,
            "chunk_size": chunk_size,
            "phase1": {
                "tokens": {
                    "input": phase1_tokens.input_tokens,
                    "output": phase1_tokens.output_tokens,
                    "total": phase1_tokens.total_tokens
                },
                "cost": {
                    "input": round(phase1_cost.input_cost, 4),
                    "output": round(phase1_cost.output_cost, 4),
                    "total": round(phase1_cost.total_cost, 4)
                }
            },
            "phase2": {
                "tokens": {
                    "input": phase2_tokens.input_tokens,
                    "output": phase2_tokens.output_tokens,
                    "total": phase2_tokens.total_tokens
                },
                "cost": {
                    "input": round(phase2_cost.input_cost, 4),
                    "output": round(phase2_cost.output_cost, 4),
                    "total": round(phase2_cost.total_cost, 4)
                }
            },
            "total": {
                "tokens": {
                    "input": total_tokens.input_tokens,
                    "output": total_tokens.output_tokens,
                    "total": total_tokens.total_tokens
                },
                "cost": {
                    "input": round(total_cost.input_cost, 4),
                    "output": round(total_cost.output_cost, 4),
                    "total": round(total_cost.total_cost, 4)
                }
            },
            "monthly_estimate": {
                "cost": round(total_cost.total_cost * 30, 2),
                "tokens": total_tokens.total_tokens * 30
            },
            "yearly_estimate": {
                "cost": round(total_cost.total_cost * 365, 2),
                "tokens": total_tokens.total_tokens * 365
            }
        }
    
    @classmethod
    def print_cost_report(cls, opportunities_per_day: int = 100, chunk_size: int | None = None):
        """Print a formatted cost report."""
        report = cls.estimate_daily_cost(opportunities_per_day, chunk_size)
        
        print("=" * 70)
        print("💰 LLM COST ESTIMATE FOR OPPORTUNITY EXTRACTION")
        print("=" * 70)
        print(f"\n📊 Configuration:")
        print(f"   Opportunities per day: {report['opportunities_per_day']}")
        print(f"   Batch size (Phase 1): {report['chunk_size']}")
        print(f"   Model: GPT-4o")
        print(f"   Pricing: ${cls.INPUT_PRICE_PER_MILLION}/1M input, ${cls.OUTPUT_PRICE_PER_MILLION}/1M output")
        
        print(f"\n🔹 Phase 1: Base Extraction (Batched)")
        print(f"   Input tokens:  {report['phase1']['tokens']['input']:,}")
        print(f"   Output tokens: {report['phase1']['tokens']['output']:,}")
        print(f"   Total tokens:  {report['phase1']['tokens']['total']:,}")
        print(f"   Cost: ${report['phase1']['cost']['total']:.4f}")
        print(f"      └─ Input:  ${report['phase1']['cost']['input']:.4f}")
        print(f"      └─ Output: ${report['phase1']['cost']['output']:.4f}")
        
        print(f"\n🔹 Phase 2: Type-Specific Extraction (Individual)")
        print(f"   Input tokens:  {report['phase2']['tokens']['input']:,}")
        print(f"   Output tokens: {report['phase2']['tokens']['output']:,}")
        print(f"   Total tokens:  {report['phase2']['tokens']['total']:,}")
        print(f"   Cost: ${report['phase2']['cost']['total']:.4f}")
        print(f"      └─ Input:  ${report['phase2']['cost']['input']:.4f}")
        print(f"      └─ Output: ${report['phase2']['cost']['output']:.4f}")
        
        print(f"\n📈 Daily Totals:")
        print(f"   Total tokens: {report['total']['tokens']['total']:,}")
        print(f"   Total cost:   ${report['total']['cost']['total']:.4f}")
        print(f"      └─ Input:  ${report['total']['cost']['input']:.4f}")
        print(f"      └─ Output: ${report['total']['cost']['output']:.4f}")
        
        print(f"\n📅 Projections:")
        print(f"   Monthly (30 days): ${report['monthly_estimate']['cost']:.2f}")
        print(f"   Yearly (365 days): ${report['yearly_estimate']['cost']:.2f}")
        
        print(f"\n💡 Cost per opportunity: ${report['total']['cost']['total'] / report['opportunities_per_day']:.4f}")
        print("=" * 70)


if __name__ == "__main__":
    # Calculate for 100 opportunities per day
    LLMCostCalculator.print_cost_report(opportunities_per_day=100)
