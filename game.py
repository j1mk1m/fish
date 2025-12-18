"""
Game state and logic for the Fish card game.
"""

import random
from typing import List, Dict, Optional, Tuple, TYPE_CHECKING
from cards import Card, HalfSuit, create_deck, create_half_suits, get_half_suit_for_card

if TYPE_CHECKING:
    from player import Player


class GameState:
    """Manages the state of a Fish game."""
    
    def __init__(self, players: List['Player']):  # type: ignore
        """
        Initialize a new game.
        
        Args:
            players: List of 6 Player objects (must be exactly 6)
        """
        if len(players) != 6:
            raise ValueError("Fish requires exactly 6 players")
        
        self.players = players
        self.half_suits = create_half_suits()
        self.deck = create_deck()
        
        # Team assignments: players 0, 2, 4 are team 0; players 1, 3, 5 are team 1
        self.teams = [[players[0], players[2], players[4]], 
                      [players[1], players[3], players[5]]]
        
        # Create name-to-player mapping
        self.name_to_player: Dict[str, 'Player'] = {p.name: p for p in players}
        
        # Oracle hand state: mapping from player name to their cards
        self.hands: Dict[str, List[Card]] = {p.name: [] for p in players}
        
        # Track which half-suits each team has collected
        self.team_points = [0, 0]  # Points for team 0 and team 1
        self.collected_half_suits = [[], []]  # Which half-suits each team has
        
        # Current game state
        self.current_player_idx = 0
        self.game_over = False
        self.winner = None
        
        # Deal cards
        self._deal_cards()
        
        # Initialize players with team information
        self._initialize_players()
    
    def _deal_cards(self):
        """Deal 9 cards to each player."""
        random.shuffle(self.deck)
        
        for i, player in enumerate(self.players):
            start_idx = i * 9
            end_idx = start_idx + 9
            hand = self.deck[start_idx:end_idx]
            hand.sort(key=lambda c: (c.suit.value if c.suit else "", c.rank.value))
            self.hands[player.name] = hand
        
        # Sync oracle hands down to player views
        self._sync_player_hands()

    def _sync_player_hands(self):
        """Push oracle hand state to each Player's local view."""
        for player in self.players:
            view = list(self.hands[player.name])
            view.sort(key=lambda c: (c.suit.value if c.suit else "", c.rank.value))
            player.hand = view
    
    def _initialize_players(self):
        """Initialize players with team information."""
        all_names = [p.name for p in self.players]
        
        for i, player in enumerate(self.players):
            team_num = 0 if i in [0, 2, 4] else 1
            player.team_number = team_num
            
            # Get opponent and teammate names
            opponent_names = [p.name for p in self.teams[1 - team_num]]
            teammate_names = [p.name for p in self.teams[team_num] if p != player]

            # Set info on player
            player.opponent_names = opponent_names
            player.teammate_names = teammate_names
            player.all_player_names = all_names
            
    
    def get_current_player(self) -> 'Player':
        """Get the player whose turn it is."""
        return self.players[self.current_player_idx]
    
    def get_current_team(self) -> int:
        """Get the team number whose turn it is."""
        return self.players[self.current_player_idx].team_number
    
    def get_team(self, player: 'Player') -> int:
        """Get the team number (0 or 1) for a player."""
        return player.team_number
    
    def get_player_by_name(self, name: str) -> 'Player':
        """Get a player by their name."""
        if name not in self.name_to_player:
            raise ValueError(f"Player {name} not found")
        return self.name_to_player[name]
    
    def can_ask_for_card(self, player: 'Player', card: Card) -> bool:
        """
        Check if a player can ask for a specific card.
        
        A player can only ask for cards in half-suits they already have a card from.
        """
        half_suit = get_half_suit_for_card(card, self.half_suits)
        if half_suit is None:
            return False
        
        # Check if player has any card in this half-suit (using oracle state)
        for card_in_hand in self.hands[player.name]:
            if half_suit.contains(card_in_hand):
                return True
        
        return False
    
    def ask_for_card(self, asker: 'Player', target_name: str, card: Card) -> Tuple[bool, Optional[Card]]:
        """
        Attempt to ask for a card from another player.
        
        Args:
            asker: The player asking for the card
            target_name: Name of the player being asked
            card: The card being requested
            
        Returns:
            Tuple of (success, card) where success is True if target had the card,
            and card is the card given (or None if not found)
        """
        target = self.get_player_by_name(target_name)
        
        if asker == target:
            raise ValueError("Cannot ask yourself for a card")
        
        if asker.team_number == target.team_number:
            raise ValueError("Cannot ask a teammate for a card")
        
        if not self.can_ask_for_card(asker, card):
            raise ValueError(f"Cannot ask for {card} - must have another card in its half-suit")
        
        # Check if target has the card (oracle state)
        target_hand = self.hands[target.name]
        asker_hand = self.hands[asker.name]

        if card in target_hand:
            target_hand.remove(card)
            asker_hand.append(card)
            asker_hand.sort(key=lambda c: (c.suit.value if c.suit else "", c.rank.value))

            # Sync updated oracle hands to players
            self._sync_player_hands()
            return (True, card)
        else:
            return (False, None)
    
    def claim_half_suit(self, claimer: 'Player', half_suit_name: str, 
                       assignment: Dict[Card, str]) -> Tuple[bool, str]:
        """
        Process a claim for a half-suit.
        
        Args:
            claimer: The player making the claim
            half_suit_name: Name of the half-suit being claimed
            assignment: Dictionary mapping each card in the half-suit to the name of player who has it
            
        Returns:
            Tuple of (success, message) where success is True if claim is correct
        """
        # Find the half-suit
        half_suit = None
        for hs in self.half_suits:
            if hs.name == half_suit_name:
                half_suit = hs
                break
        
        if half_suit is None:
            return (False, f"Half-suit '{half_suit_name}' not found")
        
        # Check if half-suit is already collected
        for team_half_suits in self.collected_half_suits:
            if half_suit in team_half_suits:
                return (False, "This half-suit has already been collected")
        
        # Verify the claim
        claimer_team = claimer.team_number
        all_cards_accounted = True
        correct_assignments = True

        # Record the true location of each card before we mutate hands
        actual_locations: Dict[Card, str] = {}
        for card in half_suit.cards:
            for player in self.players:
                if card in self.hands[player.name]:
                    actual_locations[card] = player.name
                    break

        # Check that all cards in the half-suit are accounted for
        for card in half_suit.cards:
            if card not in assignment:
                all_cards_accounted = False
                break
            
            assigned_player_name = assignment[card]
            assigned_player = self.get_player_by_name(assigned_player_name)
            
            # Check that the assigned player actually has the card (oracle state)
            if card not in self.hands[assigned_player.name]:
                correct_assignments = False
                break
            
            # Check that assigned player is on the claiming team
            if assigned_player.team_number != claimer_team:
                correct_assignments = False
                break
                
        # At this point, all_cards_accounted is True
        # Remove all cards in this half-suit from every player's hand, regardless of claim correctness
        for card in half_suit.cards:
            for player in self.players:
                hand = self.hands[player.name]
                if card in hand:
                    hand.remove(card)

        # Sync updated oracle hands to players
        self._sync_player_hands()

        if not all_cards_accounted:
            return (False, "Not all cards in the half-suit were accounted for")

        if correct_assignments:
            # Claim is correct - award to claiming team
            self.collected_half_suits[claimer_team].append(half_suit)
            self.team_points[claimer_team] += 1
            
            # Check for win condition
            if self.team_points[claimer_team] >= 5:
                self.game_over = True
                self.winner = claimer_team
            
            return (True, f"Correct claim! Team {claimer_team} now has {self.team_points[claimer_team]} points.")
        else:
            # Claim is incorrect - award to other team
            other_team = 1 - claimer_team
            self.collected_half_suits[other_team].append(half_suit)
            self.team_points[other_team] += 1

            # Build a detailed message showing actual card locations
            detail_lines = []
            for card in sorted(
                half_suit.cards,
                key=lambda c: (c.suit.value if c.suit else "", c.rank.value),
            ):
                assigned = assignment.get(card, "<unassigned>")
                actual = actual_locations.get(card, "<not in any hand>")
                detail_lines.append(
                    f"  {card}: claimed {assigned}, actual {actual}"
                )
            details = "\n".join(detail_lines)
            
            # Check for win condition
            if self.team_points[other_team] >= 5:
                self.game_over = True
                self.winner = other_team
            
            msg = (
                f"Incorrect claim! Team {other_team} gets the point. "
                f"They now have {self.team_points[other_team]} points.\n"
                f"Correct locations:\n{details}"
            )
            return (False, msg)
    
    def turnover(self):
        """Player gives up their turn. Pick a random eligbile player in the other team."""
        if self.game_over:
            return
        
        other_team = 1 - self.get_current_team()
        eligible_players = [p for p in self.players if p.team_number == other_team and p.hand]
        if not eligible_players:
            raise ValueError("No eligible players in the other team")
        
        self.current_player_idx = self.players.index(random.choice(eligible_players))
    
    def set_current_player(self, player_name: str):
        """Set the current player to a specific player by name."""
        if not self.game_over:
            if player_name not in self.name_to_player:
                raise ValueError(f"Player {player_name} not found")
            self.current_player_idx = self.players.index(self.name_to_player[player_name])
    
    def get_game_summary(self) -> str:
        """Get a summary of the current game state."""
        summary = "\n" + "=" * 60 + "\nGAME SUMMARY\n" + "-" * 60 + "\n"

        team0_collected_half_suits = ', '.join(hs.name for hs in self.collected_half_suits[0]) if self.collected_half_suits[0] else "None"
        team1_collected_half_suits = ', '.join(hs.name for hs in self.collected_half_suits[1]) if self.collected_half_suits[1] else "None"

        summary += f"Team 0: {self.team_points[0]} points ({team0_collected_half_suits})\n"
        summary += f"Team 1: {self.team_points[1]} points ({team1_collected_half_suits})\n"

        summary += "\nPlayer hands:\n"
        for player in self.players:
            summary += f"  {player.name}: {len(self.hands[player.name])} cards\n"
        summary += f"Current player: {self.get_current_player().name}\n"

        if self.game_over:
            summary += f"Game Over! Team {self.winner} wins!\n"

        summary += "=" * 60
        return summary
