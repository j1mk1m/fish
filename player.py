"""
Player classes and strategies for the Fish card game.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict, NamedTuple
from cards import Card, HalfSuit, create_half_suits, get_half_suit_for_card


class AskResult(NamedTuple):
    """Information about an ask that occurred in the game."""
    asker_name: str
    target_name: str
    card: Card
    success: bool  # True if target had the card and gave it


class Player(ABC):
    """Base class for all players."""
    
    def __init__(self, name: str):
        """Initialize a player."""
        self.name = name
        self.hand: List[Card] = []
        self.ask_history: List[AskResult] = []  # Track all asks that occurred
        self.half_suits = create_half_suits()  # All players know the half-suit structure
        self.team_number: Optional[int] = None  # Set by game: 0 or 1
        self.opponent_names: List[str] = []  # Names of opponents
        self.teammate_names: List[str] = []  # Names of teammates (excluding self)
        self.all_player_names: List[str] = []  # All player names in order 

    def display_hand(self):
        print(f"\n{self.name}'s hand ({len(self.hand)} cards):")
        if self.hand:
            # Group by half-suit for easier reading
            hand_by_half_suit: Dict[HalfSuit, List[Card]] = {}
            for card in self.hand:
                half_suit = get_half_suit_for_card(card, self.half_suits)
                if half_suit:
                    if half_suit not in hand_by_half_suit:
                        hand_by_half_suit[half_suit] = []
                    hand_by_half_suit[half_suit].append(card)
            
            for half_suit, cards in sorted(hand_by_half_suit.items(), key=lambda x: x[0].name):
                card_strs = [str(c) for c in sorted(cards, key=lambda c: (c.suit.value if c.suit else "", c.rank.value))]
                print(f"  {half_suit.name}: {', '.join(card_strs)}")
        else:
            print("  (empty)") 
    
    def receive_ask_broadcast(self, ask_result: AskResult):
        """
        Receive information about an ask that occurred.
        
        This is called by the game whenever any ask happens.
        """
        self.ask_history.append(ask_result)
    
    def get_askable_cards(self) -> List[Card]:
        """
        Get all cards this player can ask for (cards in half-suits they have).
        
        Players can only ask for cards in half-suits where they have at least one card.
        """
        askable = []
        for half_suit in self.half_suits:
            # Check if player has any card in this half-suit
            has_card_in_half_suit = any(
                half_suit.contains(card) for card in self.hand
            )
            
            if has_card_in_half_suit:
                # Add all cards in this half-suit that player doesn't have
                for card in half_suit.cards:
                    if card not in self.hand:
                        askable.append(card)
        
        return askable
    
    @abstractmethod
    def wants_to_claim(self) -> Optional[Dict]:
        """
        Called before each turn to check if this player wants to claim a half-suit.
        
        Only called if it's this player's team's turn.
        
        Returns:
            None if no claim, or dict with:
            {
                'type': 'claim',
                'half_suit_name': str,  # Name of half-suit to claim
                'assignment': Dict[Card, str]  # Maps each card to teammate name who has it
            }
        """
        pass

    @abstractmethod
    def must_claim(self) -> Dict:
        """
        Called when other team has no cards, so player must claim a half-suit.
        
        Returns:
            None if no claim, or dict with:
            {
                'type': 'claim',
                'half_suit_name': str,  # Name of half-suit to claim
                'assignment': Dict[Card, str]  # Maps each card to teammate name who has it
            }
        """
        pass

    @abstractmethod
    def choose_ask_action(self) -> Dict:
        """
        Choose an action to take on this turn (when it's this player's turn).
        
        Returns:
            Dictionary with 'type' key:
            - {'type': 'ask', 'target_name': str, 'card': Card}
            - {'type': 'pass'} (if no valid actions)
        """
        pass

    @abstractmethod
    def choose_teammate_for_turn(self, eligible_teammates: List[str]) -> Optional[str]:
        """
        Decide which teammate (by name) to give the turn to when this player has no cards.

        Args:
            eligible_teammates: Names of teammates who currently hold at least one card.

        Returns:
            The name of the chosen teammate, or None to pick random.
        """
        pass
    
    def __repr__(self):
        return f"Player({self.name})"


class RandomPlayer(Player):
    """A player that makes random valid moves."""
    
    def wants_to_claim(self) -> Optional[Dict]:
        """Randomly decide if we want to claim (if we think we can)."""
        import random
        
        # Simple heuristic: check if we have many cards in any half-suit
        # In real play, we'd need to track what teammates have from ask history
        # For now, just randomly claim sometimes if we have 4+ cards in a half-suit
        for half_suit in self.half_suits:
            my_cards_in_half_suit = [c for c in self.hand if half_suit.contains(c)]
            if len(my_cards_in_half_suit) >= 4 and random.random() < 0.1:  # 10% chance
                # Try to claim - assign cards we have to ourselves, others randomly
                assignment = {}
                for card in half_suit.cards:
                    if card in self.hand:
                        assignment[card] = self.name
                    else:
                        # Randomly assign to a teammate (this is a guess)
                        if self.teammate_names:
                            assignment[card] = random.choice(self.teammate_names)
                        else:
                            assignment[card] = self.name
                
                return {
                    'type': 'claim',
                    'half_suit_name': half_suit.name,
                    'assignment': assignment
                }
        
        return None
    
    def choose_ask_action(self) -> Dict:
        """Choose a random valid ask action."""
        import random
        
        askable_cards = self.get_askable_cards()
        if askable_cards and self.opponent_names:
            card = random.choice(askable_cards)
            target_name = random.choice(self.opponent_names)
            return {
                'type': 'ask',
                'target_name': target_name,
                'card': card
            }
        
        return {'type': 'pass'}

    def choose_teammate_for_turn(self, eligible_teammates: List[str]) -> Optional[str]:
        """Randomly choose a teammate to give the turn to (if any)."""
        import random

        if not eligible_teammates:
            return None
        return random.choice(eligible_teammates)


class GreedyPlayer(Player):
    """A player that prioritizes claiming half-suits and asks for cards they need."""
    
    def wants_to_claim(self) -> Optional[Dict]:
        """Check if we want to claim a half-suit."""
        # Simple heuristic: if we have 5+ cards in a half-suit, try to claim
        # (assuming teammates might have the rest)
        for half_suit in self.half_suits:
            my_cards_in_half_suit = [c for c in self.hand if half_suit.contains(c)]
            if len(my_cards_in_half_suit) >= 5:
                # Try to claim
                assignment = {}
                for card in half_suit.cards:
                    if card in self.hand:
                        assignment[card] = self.name
                    else:
                        # Assign to first teammate (simple heuristic)
                        if self.teammate_names:
                            assignment[card] = self.teammate_names[0]
                        else:
                            assignment[card] = self.name
                
                return {
                    'type': 'claim',
                    'half_suit_name': half_suit.name,
                    'assignment': assignment
                }
        
        return None
    
    def choose_ask_action(self) -> Dict:
        """Choose an ask action prioritizing cards we need."""
        askable_cards = self.get_askable_cards()
        
        if not askable_cards or not self.opponent_names:
            return {'type': 'pass'}
        
        # Prioritize cards in half-suits where we have the most cards
        half_suit_priority = {}
        for card in askable_cards:
            half_suit = get_half_suit_for_card(card, self.half_suits)
            if half_suit:
                my_cards_in_half_suit = len([c for c in self.hand if half_suit.contains(c)])
                if half_suit not in half_suit_priority:
                    half_suit_priority[half_suit] = my_cards_in_half_suit
        
        # Sort cards by priority (most cards in half-suit first)
        askable_cards.sort(
            key=lambda c: half_suit_priority.get(
                get_half_suit_for_card(c, self.half_suits), 0
            ),
            reverse=True
        )
        
        # Ask for the highest priority card from first opponent
        card = askable_cards[0]
        target_name = self.opponent_names[0]
        return {
            'type': 'ask',
            'target_name': target_name,
            'card': card
        }

    def choose_teammate_for_turn(self, eligible_teammates: List[str]) -> Optional[str]:
        """
        Greedy heuristic: give the turn to the first eligible teammate.

        (In a more advanced version, this could use ask_history or other heuristics.)
        """
        if not eligible_teammates:
            return None
        return eligible_teammates[0]


class HumanPlayer(Player):
    """A player controlled by human input."""
    
    def must_claim(self) -> Dict:
        """Interactively decide which half-suit to claim."""
        print(f"\n>>> {self.name}, you must claim a half-suit. <<<")
        self.display_hand()
        return self.choose_half_suit_to_claim()

    def choose_half_suit_to_claim(self) -> Dict:
        """Interactively choose a half-suit to claim."""
        print("\nHalf-suits:")
        for i, half_suit in enumerate(self.half_suits):
            print(f"  {i+1}. {half_suit.name}")
        choice = input("\nEnter half-suit number to claim: ").strip()
        return int(choice) - 1

    def wants_to_claim(self) -> Optional[Dict]:
        """Interactively decide whether to claim a half-suit."""
        print(f"\n>>> {self.name}, do you want to claim a half-suit? <<<")

        self.display_hand()

        # Show all half-suits by name (players don't know which are collected for sure)
        print("\nHalf-suits:")
        for i, half_suit in enumerate(self.half_suits):
            print(f"  {i+1}. {half_suit.name}")

        choice = input("\nEnter half-suit number to claim (or Enter to skip): ").strip()
        if not choice:
            return None

        try:
            hs_idx = int(choice) - 1
            if hs_idx < 0 or hs_idx >= len(self.half_suits):
                print("Invalid selection")
                return None

            selected_half_suit = self.half_suits[hs_idx]

            # Get assignment over self + teammates
            team_players = [self.name] + self.teammate_names
            assignment: Dict[Card, str] = {}

            print(f"\nAssign each card in {selected_half_suit.name} to a team member:")
            for card in sorted(
                selected_half_suit.cards,
                key=lambda c: (c.suit.value if c.suit else "", c.rank.value),
            ):
                print(f"\n  {card}:")
                for i, pname in enumerate(team_players):
                    print(f"    {i+1}. {pname}")

                player_idx = int(
                    input(f"  Who has {card}? (1-{len(team_players)}): ")
                ) - 1
                if player_idx < 0 or player_idx >= len(team_players):
                    raise ValueError("Invalid player selection")
                assignment[card] = team_players[player_idx]

            return {
                "type": "claim",
                "half_suit_name": selected_half_suit.name,
                "assignment": assignment,
            }
        except (ValueError, IndexError) as e:
            print(f"Invalid input: {e}")
            return None
    
    def choose_ask_action(self) -> Dict:
        """Interactively choose an ask action (or pass)."""
        print(f"\n>>> {self.name}'s turn <<<")
        self.display_hand()

        askable_cards = self.get_askable_cards()
        opponent_names = self.opponent_names

        if not askable_cards:
            print("\nNo cards you can ask for!")
            return {"type": "pass"}

        if not opponent_names:
            print("\nNo opponents available!")
            return {"type": "pass"}

        # Show askable cards grouped by half-suit
        print("\nCards you can ask for:")
        askable_by_half_suit: Dict[HalfSuit, List[Card]] = {}
        for card in askable_cards:
            half_suit = get_half_suit_for_card(card, self.half_suits)
            if half_suit:
                if half_suit not in askable_by_half_suit:
                    askable_by_half_suit[half_suit] = []
                askable_by_half_suit[half_suit].append(card)

        card_list: List[Card] = []
        idx = 1
        for half_suit, cards in sorted(
            askable_by_half_suit.items(), key=lambda x: x[0].name
        ):
            print(f"\n  {half_suit.name}:")
            for card in sorted(
                cards, key=lambda c: (c.suit.value if c.suit else "", c.rank.value)
            ):
                print(f"    {idx}. {card}")
                card_list.append(card)
                idx += 1

        # Get card choice
        try:
            card_idx = int(input(f"\nSelect a card (1-{len(card_list)}): ")) - 1
            if card_idx < 0 or card_idx >= len(card_list):
                raise ValueError("Invalid card selection")
            selected_card = card_list[card_idx]
        except ValueError as e:
            print(f"Invalid input: {e}")
            return {"type": "pass"}

        # Get target opponent
        print("\nOpponents:")
        for i, opp_name in enumerate(opponent_names):
            print(f"  {i+1}. {opp_name}")

        try:
            opp_idx = int(
                input(f"Select an opponent (1-{len(opponent_names)}): ")
            ) - 1
            if opp_idx < 0 or opp_idx >= len(opponent_names):
                raise ValueError("Invalid opponent selection")
            target_name = opponent_names[opp_idx]
        except ValueError as e:
            print(f"Invalid input: {e}")
            return {"type": "pass"}

        return {
            "type": "ask",
            "target_name": target_name,
            "card": selected_card,
        }

    def choose_teammate_for_turn(self, eligible_teammates: List[str]) -> Optional[str]:
        """Ask the human which teammate should receive the turn when they have no cards."""
        if not eligible_teammates:
            return None

        print(f"\n{self.name}, you have no cards.")
        print("You may give your turn to a teammate:")
        for i, tm in enumerate(eligible_teammates):
            print(f"  {i+1}. {tm}")

        choice = input(
            f"Select teammate (1-{len(eligible_teammates)}) or Enter to skip: "
        ).strip()
        if not choice:
            return None

        try:
            idx = int(choice) - 1
            if 0 <= idx < len(eligible_teammates):
                return eligible_teammates[idx]
        except ValueError:
            pass

        print("Invalid choice, keeping normal turn order.")
        return None
