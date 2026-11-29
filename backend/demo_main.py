"""Offline demo entrypoint: no API key and no AI model.

It answers /chat by quoting the best matching reviewed passage with its
citation. Use it to try the page on a laptop. The real model entrypoint is
approved_main.py.
"""

from knowledge import KnowledgeBase, NO_EVIDENCE_REPLY, cited_reply
from main import create_app

DEMO_NOTE = "(وضع تجريبي بدون ذكاء اصطناعي: ده نص المقطع المطابق كما هو.)\n"


class OfflineDemoGenerator:
    def __init__(self, knowledge: KnowledgeBase | None = None):
        self._knowledge = knowledge if knowledge is not None else KnowledgeBase.load()

    async def generate(self, message: str) -> str:
        passages = self._knowledge.retrieve(message)
        if not passages:
            return NO_EVIDENCE_REPLY
        best = passages[0]
        return DEMO_NOTE + cited_reply(f"{best['text']} [{best['id']}]", [best])


app = create_app(generator=OfflineDemoGenerator())
