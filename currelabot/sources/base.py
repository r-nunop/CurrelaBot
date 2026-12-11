from abc import ABC, abstractmethod

from currelabot.models import Offer, SrcConfig


class BaseSrc(ABC):
    def __init__(self, cfg: SrcConfig) -> None:
        self.cfg = cfg

    @abstractmethod
    def fetch_offers(self) -> list[Offer]:
        """Fetch offers from the source."""
