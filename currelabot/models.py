from dataclasses import dataclass, field


@dataclass
class Offer:                    # Job Offer
    ext_id: str
    src: str
    title: str
    comp: str
    location: str
    url: str
    type: str = "unspecified"   # ex. internship, remote, hybrid...
    salary: str | None = None
    pub_at: str | None = None

@dataclass
class Alert:                    # Job Alert Configuration
    id: int | None
    keywords: str
    location: str
    type: str = "all"
    send_email: bool = False
    active: bool = True

@dataclass
class SrcConfig:                # Configuration from sources
    name: str
    type: str                   # ex. restAPI or Static Scrapper
    url: str
    enabled: bool = True
    params: dict[str, str] = field(default_factory=dict)
    headers: dict[str, str] = field(default_factory=dict)
    mapping: dict[str, str] = field(default_factory=dict)
