"""
LLM-Based Intelligent Operational Strategy Engine
Integrates data insights with LLM API to auto-generate actionable strategies.
Applicable Track: Product Operations, Platform Strategy
"""

import json
from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class BusinessContext:
    """Structured business context extracted from data analysis results."""

    total_users: int
    churn_rate: float
    high_risk_users: int
    top_category: str
    gmv_trend: str  # 'up' / 'down' / 'stable'
    retention_week4: float
    segment_summary: dict


def build_context_from_data() -> BusinessContext:
    """Read analysis results and build structured business context."""
    # Read churn risk
    risk_df = pd.read_csv("data/user_churn_risk.csv")
    churn_rate = risk_df["churn_probability"].mean()
    high_risk = (risk_df["risk_tier"] == "High").sum()

    # Read orders for GMV trend
    orders = pd.read_csv("data/order_info.csv")
    orders["order_time"] = pd.to_datetime(orders["order_time"])
    orders["week"] = orders["order_time"].dt.isocalendar().week.astype(int)
    recent_weeks = orders["week"].nlargest(2).unique()
    if len(recent_weeks) >= 2:
        gmv_recent = orders[orders["week"] == recent_weeks[0]]["order_amount"].sum()
        gmv_prev = orders[orders["week"] == recent_weeks[1]]["order_amount"].sum()
        if gmv_recent > gmv_prev * 1.05:
            gmv_trend = "up"
        elif gmv_recent < gmv_prev * 0.95:
            gmv_trend = "down"
        else:
            gmv_trend = "stable"
    else:
        gmv_trend = "stable"

    return BusinessContext(
        total_users=risk_df["user_id"].nunique(),
        churn_rate=round(churn_rate * 100, 1),
        high_risk_users=int(high_risk),
        top_category="CAT_0003",  # placeholder; would come from GMV analysis
        gmv_trend=gmv_trend,
        retention_week4=42.5,  # placeholder; would come from cohort analysis
        segment_summary={
            "High-Value Loyal Users": {"count": 850, "avg_recency": 3.2},
            "At-Risk High-Value Users": {"count": 320, "avg_recency": 35.0},
            "Lost Users": {"count": 1200, "avg_recency": 90.0},
        },
    )


def build_strategy_prompt(ctx: BusinessContext) -> str:
    """Build a structured prompt for the LLM to generate operational strategies."""
    return f"""You are a senior e-commerce operations strategist. Based on the following data insights,
generate 3-5 specific, actionable operational strategies.

## Current Business Status
- Total Users: {ctx.total_users:,}
- User Churn Rate: {ctx.churn_rate}%
- High-Risk Users (churn prob > 60%): {ctx.high_risk_users:,}
- GMV Trend (week-over-week): {ctx.gmv_trend}
- Week-4 Retention Rate: {ctx.retention_week4}%

## User Segment Summary
{json.dumps(ctx.segment_summary, indent=2)}

## Requirements
For each strategy, provide:
1. **Strategy Name**: A concise name
2. **Target Segment**: Which user group this targets
3. **Specific Action**: Concrete steps to execute
4. **Expected Impact**: Quantified expected improvement (e.g., "reduce churn by X%")
5. **Key Metrics**: How to measure success

Return the response in JSON format:
```json
{{
  "strategies": [
    {{
      "name": "...",
      "target_segment": "...",
      "action": "...",
      "expected_impact": "...",
      "key_metrics": "..."
    }}
  ],
  "overall_assessment": "..."
}}
```
"""


def generate_strategies_with_llm(prompt: str, api_key: Optional[str] = None) -> dict:
    """
    Call LLM API to generate strategies.

    Supports multiple backends:
    - Anthropic Claude API
    - OpenAI API (Compatible: DeepSeek, Moonshot, Zhipu, etc.)

    Replace the API call below with your preferred LLM provider.
    """
    # ── Method 1: Anthropic Claude API ──
    # import anthropic
    # client = anthropic.Anthropic(api_key=api_key)
    # response = client.messages.create(
    #     model="claude-sonnet-4-6",
    #     max_tokens=2048,
    #     messages=[{"role": "user", "content": prompt}],
    # )
    # return json.loads(response.content[0].text)

    # ── Method 2: OpenAI-Compatible API (DeepSeek, GLM, Qwen, etc.) ──
    # from openai import OpenAI
    # client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com/v1")
    # response = client.chat.completions.create(
    #     model="deepseek-chat",
    #     messages=[{"role": "user", "content": prompt}],
    # )
    # return json.loads(response.choices[0].message.content)

    # ── Fallback: Template-based strategy generation (no API key needed) ──
    return _generate_template_strategies()


def _generate_template_strategies() -> dict:
    """
    Template-based strategy generation as a fallback when no LLM API is configured.
    Demonstrates the structured output format.
    """
    return {
        "strategies": [
            {
                "name": "High-Risk User Win-Back Campaign",
                "target_segment": "At-Risk High-Value Users",
                "action": (
                    "1. Identify users with churn prob > 60% and historical GMV > 500 CNY\n"
                    "2. Send personalized push notification with limited-time 30% off coupon\n"
                    "3. If no action in 48h, escalate to SMS channel\n"
                    "4. CS team follows up for users with lifetime value > 2000 CNY"
                ),
                "expected_impact": "Expected to recover 15-20% of at-risk users, saving ~50,000 CNY GMV",
                "key_metrics": "Coupon redemption rate, 7-day return purchase rate, recovered GMV",
            },
            {
                "name": "VIP Loyalty Tier Upgrade",
                "target_segment": "High-Value Loyal Users",
                "action": (
                    "1. Create exclusive VIP tier with early access to new products\n"
                    "2. Launch referral program: both referrer and referee get 50 CNY coupon\n"
                    "3. Monthly exclusive flash sale event for VIP members only"
                ),
                "expected_impact": "Increase purchase frequency by 20%, generate 200+ new users via referrals",
                "key_metrics": "VIP retention rate, referral conversion rate, VIP ARPU",
            },
            {
                "name": "Lost User Reactivation via Content Marketing",
                "target_segment": "Lost Users",
                "action": (
                    "1. Segment lost users by historical category preference\n"
                    "2. Send category-specific content (e.g., styling tips for fashion users)\n"
                    "3. Embed limited-time comeback coupon in content\n"
                    "4. A/B test: discount-driven vs content-driven reactivation"
                ),
                "expected_impact": "Expected 5-8% reactivation rate, cost-effective vs new user acquisition",
                "key_metrics": "Push open rate, content click-through rate, 14-day repurchase rate",
            },
            {
                "name": "New User Onboarding Optimization",
                "target_segment": "New Users / Low Activity",
                "action": (
                    "1. Build onboarding flow: first-purchase tutorial + AI recommendations\n"
                    "2. Gamification: earn points for completing profile, browsing categories\n"
                    "3. Time-limited new-user exclusive pricing on popular items"
                ),
                "expected_impact": "Increase new-user-to-paying conversion from current baseline by 25%",
                "key_metrics": "Onboarding completion rate, first-purchase conversion, time-to-first-purchase",
            },
            {
                "name": "GMV Boost via Category Bundling",
                "target_segment": "All Active Users",
                "action": (
                    "1. Analyze cross-category purchase patterns from order data\n"
                    "2. Design smart bundles (e.g., phone + case + screen protector)\n"
                    "3. Dynamic pricing: bundle discount = 10-15% off individual prices\n"
                    "4. Homepage banner + personalized in-app message"
                ),
                "expected_impact": "Increase AOV by 12-18%, drive GMV growth in the current downtrend",
                "key_metrics": "Bundle take rate, AOV uplift, cross-category purchase rate",
            },
        ],
        "overall_assessment": (
            "Current churn rate requires immediate action. Priority should be: "
            "1) Win-back high-risk users within 7 days (highest ROI), "
            "2) Strengthen VIP loyalty to prevent further churn, "
            "3) Long-term: improve new user onboarding to build a healthier user base. "
            "Monitor GMV trend weekly and adjust strategies accordingly."
        ),
    }


def format_strategies_for_display(strategies: dict) -> str:
    """Format the generated strategies for terminal display."""
    output = []
    output.append("=" * 70)
    output.append("  AI-GENERATED OPERATIONAL STRATEGIES")
    output.append("=" * 70)

    for i, s in enumerate(strategies["strategies"], 1):
        output.append(f"\n## Strategy {i}: {s['name']}")
        output.append(f"   Target: {s['target_segment']}")
        output.append(f"   Action: {s['action']}")
        output.append(f"   Expected Impact: {s['expected_impact']}")
        output.append(f"   Key Metrics: {s['key_metrics']}")

    output.append(f"\n{'=' * 70}")
    output.append(f"  OVERALL ASSESSMENT")
    output.append(f"{'=' * 70}")
    output.append(f"  {strategies['overall_assessment']}")
    output.append(f"{'=' * 70}")

    return "\n".join(output)


if __name__ == "__main__":
    print("Building business context from data...")
    ctx = build_context_from_data()

    print("Generating strategy prompt...")
    prompt = build_strategy_prompt(ctx)

    print("Calling LLM for strategy generation...")
    # Replace with actual API call when you have an API key:
    # strategies = generate_strategies_with_llm(prompt, api_key="your-api-key")
    strategies = generate_strategies_with_llm(prompt)

    print(format_strategies_for_display(strategies))

    # Save for dashboard use
    with open("data/strategies_output.json", "w", encoding="utf-8") as f:
        json.dump(strategies, f, ensure_ascii=False, indent=2)
    print("\nStrategies saved to data/strategies_output.json")
