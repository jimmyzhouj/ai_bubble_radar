

## Project Objective: 
The primary objective of this project is to monitor signals of a potential short-term burst of the AI bubble. From reliable sources like like Reuters, FT, and TechCrunch.

## Key Monitoring Indicators:

1. OpenAI Revenue: Any credible report of OpenAI missing its own run-rate targets, or a material increase in cach burn /financing difficulty.
2. OpenAI any renegotiation of major capacity deals.
3. OpenAI Active Users: 2-3 consecutive months of MAU decline.
4. OpenAI MALU decline in "high intent" usage (work/coding), not just casual chats.
5. OpenAI Paying Users: The number of paying subscribers starts to decrease.
6. Nvidia Earnings: data-center segment growth, and next-quarter guidance vs consensus.
7. Big Tech Capex: Meta, Microsoft, Google, or Amazon announce reductions in data center investment.
8. OpenAI monthly revenue growth
9. OpenAI monthly paid users growth


## “Bubble Burst Probability” scoring model (simple, robust)

You can treat your five indicators as a composite risk score updated monthly:

### Assign weights:

OpenAI revenue growth: 30%
OpenAI paid users: 25% 
OpenAI active users: 15%
Hyperscaler capex cuts: 20%
Nvidia miss/guide-down: 10%

### Convert each to a 0–100 risk subscore (example):

Revenue YoY <20% for 2 months → 80; for 1 month → 50
Paid users down QoQ → 80 (unless enterprise seats up enough to offset)
MAU down 2 months across 2 trackers → 70
Capex cut by 1 hyperscaler → 60; by 2+ within 90 days → 90
NVDA miss + guide-down → 85

Then compute: Risk = Σ(weight × subscore).

### Interpretation suggestion:

0–30: “noise / normal volatility”
30–60: “bubble risk rising (de-risk gradually)”
60–80: “high probability of repricing event”
80–100: “burst likely underway / contagion risk”       

