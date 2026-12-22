from app.services.scoring_rules import determine_level, score_message


class RiskScoringAgent:
    def analyze(self, message: str, already_acted: bool = False) -> int:
        return score_message(message, already_acted=already_acted)

    def determine_level(self, score: int) -> str:
        return determine_level(score)
