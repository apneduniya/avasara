"""
Cost Comparison: GPT-4o vs GPT-4o-mini vs Gemini Flash

Shows cost differences between models for opportunity extraction.
"""

from typing import Dict
from dataclasses import dataclass


@dataclass
class TokenEstimate:
    input_tokens: int
    output_tokens: int
    
    @property
    def total_tokens(self) -> int:
        return self.input_tokens + self.output_tokens


@dataclass
class CostEstimate:
    input_cost: float
    output_cost: float
    
    @property
    def total_cost(self) -> float:
        return self.input_cost + self.output_cost


# Token estimates (same for all models)
PHASE1_SYSTEM_PROMPT_TOKENS = 500
PHASE1_USER_PROMPT_PER_OPP = 400
PHASE1_RESPONSE_PER_OPP = 300
DEFAULT_CHUNK_SIZE = 10

PHASE2_SYSTEM_PROMPT_TOKENS = 300
PHASE2_USER_PROMPT_PER_OPP = 400
PHASE2_RESPONSE_PER_OPP = 200


def estimate_phase1_tokens(num_opportunities: int, chunk_size: int = 10) -> TokenEstimate:
    num_batches = (num_opportunities + chunk_size - 1) // chunk_size
    input_per_batch = PHASE1_SYSTEM_PROMPT_TOKENS + (PHASE1_USER_PROMPT_PER_OPP * chunk_size)
    output_per_batch = PHASE1_RESPONSE_PER_OPP * chunk_size
    return TokenEstimate(
        input_tokens=input_per_batch * num_batches,
        output_tokens=output_per_batch * num_batches
    )


def estimate_phase2_tokens(num_opportunities: int) -> TokenEstimate:
    input_per_opp = PHASE2_SYSTEM_PROMPT_TOKENS + PHASE2_USER_PROMPT_PER_OPP
    output_per_opp = PHASE2_RESPONSE_PER_OPP
    return TokenEstimate(
        input_tokens=input_per_opp * num_opportunities,
        output_tokens=output_per_opp * num_opportunities
    )


def calculate_model_cost(tokens: TokenEstimate, input_price: float, output_price: float) -> CostEstimate:
    input_cost = (tokens.input_tokens / 1_000_000) * input_price
    output_cost = (tokens.output_tokens / 1_000_000) * output_price
    return CostEstimate(input_cost=input_cost, output_cost=output_cost)


def compare_models(opportunities_per_day: int = 100):
    """Compare costs across different models."""
    
    phase1_tokens = estimate_phase1_tokens(opportunities_per_day)
    phase2_tokens = estimate_phase2_tokens(opportunities_per_day)
    
    total_tokens = TokenEstimate(
        input_tokens=phase1_tokens.input_tokens + phase2_tokens.input_tokens,
        output_tokens=phase1_tokens.output_tokens + phase2_tokens.output_tokens
    )
    
    models = [
        {"name": "GPT-4o", "input": 2.50, "output": 10.00},
        {"name": "GPT-4o-mini", "input": 0.15, "output": 0.60},
        {"name": "Gemini 1.5 Flash", "input": 0.075, "output": 0.30},
    ]
    
    print("=" * 80)
    print("💰 MODEL COST COMPARISON (100 Opportunities/Day)")
    print("=" * 80)
    print(f"\n📊 Token Usage (same for all models):")
    print(f"   Total tokens/day: {total_tokens.total_tokens:,}")
    print(f"      └─ Input:  {total_tokens.input_tokens:,}")
    print(f"      └─ Output: {total_tokens.output_tokens:,}")
    
    print(f"\n💵 Daily Cost Comparison:\n")
    
    results = []
    for model in models:
        cost = calculate_model_cost(total_tokens, model["input"], model["output"])
        monthly = cost.total_cost * 30
        yearly = cost.total_cost * 365
        
        results.append({
            "model": model["name"],
            "daily": cost.total_cost,
            "monthly": monthly,
            "yearly": yearly,
            "per_opp": cost.total_cost / opportunities_per_day
        })
        
        print(f"   {model['name']:20s} | Daily: ${cost.total_cost:6.4f} | Monthly: ${monthly:6.2f} | Yearly: ${yearly:7.2f}")
        print(f"   {'':20s} | Per opp: ${cost.total_cost / opportunities_per_day:.6f}")
    
    print(f"\n💡 Cost Savings vs GPT-4o:")
    gpt4o_daily = results[0]["daily"]
    for result in results[1:]:
        savings = gpt4o_daily - result["daily"]
        savings_pct = (savings / gpt4o_daily) * 100
        monthly_savings = savings * 30
        yearly_savings = savings * 365
        
        print(f"   {result['model']:20s} | Save ${savings:.4f}/day ({savings_pct:.1f}%) | ${monthly_savings:.2f}/mo | ${yearly_savings:.2f}/yr")
    
    print("\n" + "=" * 80)
    print("⚠️  Note: GPT-4o-mini and Gemini Flash may have slightly lower accuracy.")
    print("   Consider using GPT-4o for Phase 1 (classification) and cheaper models for Phase 2 (details).")
    print("=" * 80)


if __name__ == "__main__":
    compare_models(opportunities_per_day=100)
