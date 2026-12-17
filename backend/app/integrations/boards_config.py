from typing import Dict, List

# Maintainable employer ATS board configuration.
# Each entry maps an ATS key to a list of public board tokens/slugs.
DEFAULT_ATS_BOARDS: Dict[str, List[Dict[str, str]]] = {
    "greenhouse": [
        {"company": "Stripe", "board_token": "stripe"},
        {"company": "Databricks", "board_token": "databricks"},
        {"company": "Anthropic", "board_token": "anthropic"},
        {"company": "Figma", "board_token": "figma"},
        {"company": "Razorpay", "board_token": "razorpay"},
    ],
    "lever": [
        {"company": "Netflix", "board_token": "netflix"},
        {"company": "Palantir", "board_token": "palantir"},
        {"company": "Spotify", "board_token": "spotify"},
        {"company": "Atlassian", "board_token": "atlassian"},
    ],
    "ashby": [
        {"company": "OpenAI", "board_token": "openai"},
        {"company": "Linear", "board_token": "linear"},
        {"company": "Perplexity", "board_token": "perplexity"},
        {"company": "Ramp", "board_token": "ramp"},
    ],
    "smartrecruiters": [
        {"company": "Visa", "board_token": "Visa"},
        {"company": "Bosch", "board_token": "BoschGroup"},
        {"company": "Adidas", "board_token": "adidas"},
    ],
}
