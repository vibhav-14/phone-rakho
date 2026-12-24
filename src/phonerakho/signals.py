"""The things we listen for in a call.

in_scam / in_genuine: how often we expect the signal in each kind of call.
They are hand-set starting guesses, not measured rates.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Signal:
    id: str
    label: str
    question: str
    in_scam: float
    in_genuine: float
    harm: bool = False
    reassuring: bool = False

    @property
    def ratio(self) -> float:
        return self.in_scam / self.in_genuine


SIGNALS = [
    Signal(
        "authority",
        "Claims to be an official",
        "Is someone on this call claiming to speak for the police, a government department, "
        "a court, a regulator, a bank, a utility or a courier company?",
        0.95, 0.15,
    ),
    Signal(
        "accusation",
        "Links you to a crime",
        "Is the person being called told that they, their ID, their account or their relative "
        "is involved in a crime or an illegal parcel?",
        0.90, 0.05,
    ),
    Signal(
        "threat",
        "Threatens you with a deadline",
        "Is the person being called threatened with arrest, a raid, or losing an account, "
        "pension, phone or electricity service very soon?",
        0.80, 0.10,
    ),
    Signal(
        "channel",
        "Moves you to video or another caller",
        "Is the person being called asked to move to a video call or another app, "
        "or handed over to a supposed officer?",
        0.60, 0.08,
    ),
    Signal(
        "isolation",
        "Cuts you off from others",
        "Is the person being called told by an official or a stranger to keep the call secret, "
        "stay alone, or avoid talking to family or anyone else?",
        0.80, 0.02, harm=True,
    ),
    Signal(
        "custody",
        "Holds you on the call",
        "Is the person being called told that they must not hang up or leave the camera, "
        "or that they are under digital arrest or observation?",
        0.60, 0.015, harm=True,
    ),
    Signal(
        "money",
        "Asks for money to clear your name",
        "Is an official or a stranger asking the person being called to move or deposit money "
        "for verification, safety, clearance, a refundable security or to avoid trouble?",
        0.90, 0.02, harm=True,
    ),
    Signal(
        "secrets",
        "Asks for a code or your screen",
        "Is the person being called asked to read out a bank code, PIN or password, or to share "
        "their screen or install an app? Answer no for a parcel delivery code given at the door.",
        0.50, 0.02, harm=True,
    ),
    Signal(
        "safe_route",
        "Lets you check independently",
        "Does the caller let the person deal with this in their own time by visiting an office "
        "or branch in person, or by calling the official printed number?",
        0.05, 0.40, reassuring=True,
    ),
]

BY_ID = {s.id: s for s in SIGNALS}
