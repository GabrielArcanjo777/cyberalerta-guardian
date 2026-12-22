import re
from typing import List

from app.services.text_normalization import normalize_text

# Palavra inteira: "pai" nao pode casar com "pais" nem "mae" com "maestro".
_PATTERNS = (
    ("vinculo familiar", r"\b(pai|mae|filh[oa]|net[oa]|familia|prim[oa]|vo|avo|ti[oa])\b"),
    ("urgencia", r"\b(urgent\w*|imediat\w*|agora|rapido|reuniao)\b"),
    ("numero novo", r"\b(numero novo|novo numero|(troquei|mudei) de numero|celular quebrou)\b"),
    ("pedido financeiro", r"\b(pix|transferencia|dinheiro|pagar)\b"),
    ("pedido para nao ligar", r"\b(nao lig\w*|nao conte|so voce|isolamento)\b"),
    ("promessa financeira", r"\b(taxa|emprego|ganhar dinheiro)\b"),
)
_COMPILED = tuple((label, re.compile(pattern)) for label, pattern in _PATTERNS)


class ManipulationAnalysisAgent:
    def analyze(self, message: str) -> List[str]:
        text = normalize_text(message)
        return [label for label, pattern in _COMPILED if pattern.search(text)]
