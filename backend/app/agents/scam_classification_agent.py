from app.services.text_normalization import normalize_text


class ScamClassificationAgent:
    FAMILY_TERMS = {"filho", "filha", "neto", "neta", "irmao", "irma", "mae", "pai", "familia", "familiares"}

    def analyze(self, channel: str, action_type: str, message: str) -> str:
        text = normalize_text(message)
        if action_type.lower() in {"pix", "pagamento"} and self.FAMILY_TERMS & set(_words(text)):
            return "falso familiar pedindo Pix"
        if "premio" in text or "sorteio" in text:
            return "falso prêmio"
        if "banco" in text:
            return "falso banco com link" if "link" in text or "http" in text else "falso banco"
        if "codigo" in text or "sms" in text:
            return "pedido de código SMS"
        if "app remoto" in text or "suporte" in text:
            return "falso suporte com app remoto"
        if "taxa" in text or "emprego" in text:
            return "falso emprego pedindo taxa"
        if "link" in text or "http" in text:
            return "link suspeito"
        return UNKNOWN_SCAM


UNKNOWN_SCAM = "golpe desconhecido"


def _words(text: str) -> list[str]:
    return "".join(char if char.isalnum() else " " for char in text).split()
