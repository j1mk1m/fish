"""
Card and Half-Suit definitions for the Fish card game.
"""

from enum import Enum
from typing import List, Set, Optional


class Suit(Enum):
    """Standard card suits."""
    HEARTS = "Hearts"
    DIAMONDS = "Diamonds"
    CLUBS = "Clubs"
    SPADES = "Spades"


class Rank(Enum):
    """Card ranks."""
    TWO = 2
    THREE = 3
    FOUR = 4
    FIVE = 5
    SIX = 6
    SEVEN = 7
    EIGHT = 8
    NINE = 9
    TEN = 10
    JACK = 11
    QUEEN = 12
    KING = 13
    ACE = 14
    JOKER = 15  # Special rank for jokers


class Card:
    """Represents a single card."""
    
    def __init__(self, rank: Rank, suit: Optional[Suit] = None, joker_id: Optional[int] = None):
        """
        Initialize a card.
        
        Args:
            rank: The rank of the card
            suit: The suit (None for jokers)
            joker_id: 1 or 2 to distinguish jokers (only for JOKER rank)
        """
        self.rank = rank
        self.suit = suit
        self.joker_id = joker_id
        
        if rank == Rank.JOKER:
            if joker_id is None:
                raise ValueError("Jokers must have a joker_id (1 or 2)")
            if joker_id not in [1, 2]:
                raise ValueError("joker_id must be 1 or 2")
        elif suit is None:
            raise ValueError("Non-joker cards must have a suit")
    
    def __eq__(self, other):
        if not isinstance(other, Card):
            return False
        return (self.rank == other.rank and 
                self.suit == other.suit and 
                self.joker_id == other.joker_id)
    
    def __hash__(self):
        return hash((self.rank, self.suit, self.joker_id))
    
    def __repr__(self):
        if self.rank == Rank.JOKER:
            return f"Joker{self.joker_id}"
        rank_str = {
            Rank.TWO: "2", Rank.THREE: "3", Rank.FOUR: "4", Rank.FIVE: "5",
            Rank.SIX: "6", Rank.SEVEN: "7", Rank.EIGHT: "8", Rank.NINE: "9",
            Rank.TEN: "10", Rank.JACK: "J", Rank.QUEEN: "Q", Rank.KING: "K", Rank.ACE: "A"
        }[self.rank]
        return f"{rank_str}{self.suit.value[0]}"
    
    def __str__(self):
        return self.__repr__()


class HalfSuit:
    """Represents a half-suit in the Fish game."""
    
    def __init__(self, name: str, cards: List[Card]):
        """
        Initialize a half-suit.
        
        Args:
            name: Human-readable name (e.g., "Low Hearts", "High Spades", "Eights and Jokers")
            cards: List of cards in this half-suit
        """
        self.name = name
        self.cards = set(cards)
        self.card_list = cards  # Preserve order
    
    def contains(self, card: Card) -> bool:
        """Check if a card belongs to this half-suit."""
        return card in self.cards
    
    def __repr__(self):
        return f"HalfSuit({self.name}, {len(self.cards)} cards)"
    
    def __str__(self):
        return self.name


def create_deck() -> List[Card]:
    """Create a standard 54-card deck (52 standard + 2 jokers)."""
    deck = []
    
    # Standard cards (2-7 and 9-Ace for each suit)
    for suit in Suit:
        # Low cards: 2-7
        for rank in [Rank.TWO, Rank.THREE, Rank.FOUR, Rank.FIVE, Rank.SIX, Rank.SEVEN]:
            deck.append(Card(rank, suit))
        # High cards: 9-Ace
        for rank in [Rank.NINE, Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE]:
            deck.append(Card(rank, suit))
        # Eights
        deck.append(Card(Rank.EIGHT, suit))
    
    # Two distinguishable jokers
    deck.append(Card(Rank.JOKER, None, joker_id=1))
    deck.append(Card(Rank.JOKER, None, joker_id=2))
    
    return deck


def create_half_suits() -> List[HalfSuit]:
    """Create all 9 half-suits for the Fish game."""
    half_suits = []
    
    # Low half-suits (2-7) for each suit
    for suit in Suit:
        cards = [Card(rank, suit) for rank in 
                 [Rank.TWO, Rank.THREE, Rank.FOUR, Rank.FIVE, Rank.SIX, Rank.SEVEN]]
        half_suits.append(HalfSuit(f"Low {suit.value}", cards))
    
    # High half-suits (9-Ace) for each suit
    for suit in Suit:
        cards = [Card(rank, suit) for rank in 
                 [Rank.NINE, Rank.TEN, Rank.JACK, Rank.QUEEN, Rank.KING, Rank.ACE]]
        half_suits.append(HalfSuit(f"High {suit.value}", cards))
    
    # Special half-suit: Eights and Jokers
    eights = [Card(Rank.EIGHT, suit) for suit in Suit]
    jokers = [Card(Rank.JOKER, None, joker_id=1), Card(Rank.JOKER, None, joker_id=2)]
    half_suits.append(HalfSuit("Eights and Jokers", eights + jokers))
    
    return half_suits


def get_half_suit_for_card(card: Card, half_suits: List[HalfSuit]) -> Optional[HalfSuit]:
    """Get the half-suit that contains a given card."""
    for half_suit in half_suits:
        if half_suit.contains(card):
            return half_suit
    return None

