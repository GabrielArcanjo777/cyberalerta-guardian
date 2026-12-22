from typing import List


class ProofOfTrustAgent:
    def analyze(self, action_type: str) -> List[str]:
        proof = [
            "Não responda o número novo.",
            "Ligue para o número antigo da pessoa.",
            "Confirme por chamada de voz.",
            "Não faça Pix até confirmar por outro canal.",
        ]
        if action_type.lower() != "pix":
            proof.append("Verifique a origem da solicitação antes de agir.")
        return proof
