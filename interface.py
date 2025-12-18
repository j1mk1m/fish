"""
User interface for the Fish card game.
"""

from typing import List, Optional, Dict
from cards import Card, HalfSuit, get_half_suit_for_card
from game import GameState
from player import Player, HumanPlayer, AskResult


class GameInterface:
    """Handles user interaction for the Fish game."""
    
    def __init__(self, game: GameState):
        """Initialize the interface with a game."""
        self.game = game
        self.human_players: List[HumanPlayer] = [
            p for p in game.players if isinstance(p, HumanPlayer)
        ]
   
    def display_action_result(self, player: Player, action: Dict, result: Optional[str] = None):
        """Display the result of an action."""
        if action['type'] == 'ask':
            target_name = action['target_name']
            card = action['card']
            print(f"\n{player.name} asks {target_name} for {card}")
            if result:
                print(f"  Result: {result}")
        elif action['type'] == 'claim':
            half_suit_name = action['half_suit_name']
            print(f"\n{player.name} claims {half_suit_name}!")
            if result:
                print(f"  Result: {result}")
        elif action['type'] == 'pass':
            print(f"\n{player.name} passes")
    
    def run_game(self):
        """Run the game loop."""
        print("\n" + "=" * 60)
        print("Welcome to Fish!")
        print("=" * 60)

        turn_count = 0
        max_turns = 1000  # Safety limit
        
        while not self.game.game_over and turn_count < max_turns:
            print(self.game.get_game_summary())
            claimed = False
            turn_count += 1

            # Claim Phase: check if any player wants to claim 
            current_player = self.game.get_current_player()
            team_players = self.game.teams[current_player.team_number]
            teammates = [p for p in team_players if p is not current_player]
            opponents = [p for p in self.game.players if p is not current_player and p.team_number != current_player.team_number]

            claim_order = [current_player] + teammates + opponents

            claim_dict = None
            claimer = None
            for p in claim_order:
                maybe_claim = p.wants_to_claim()
                if maybe_claim is not None:
                    claim_dict = maybe_claim
                    claimer = p
                    break
            
            if claimer is not None:
                success, message = self.game.claim_half_suit(
                    claimer, claim_dict['half_suit_name'], claim_dict['assignment']
                )
                self.display_action_result(claimer, claim_dict, message)
                claimed = True
                if self.game.game_over:
                    break
            
            if claimed:
                continue
                        
            # If current player has no cards, allow them to pass the turn to a teammate
            if not current_player.hand:
                eligible_teammates = [p.name for p in teammates if p is not current_player and p.hand]
                if eligible_teammates:
                    chosen_name = current_player.choose_teammate_for_turn(eligible_teammates)
                    if chosen_name and chosen_name in eligible_teammates:
                        self.game.set_current_player(chosen_name)
                    else:
                        # Pick random elgible teammate
                        chosen_name = random.choice(eligible_teammates)
                        self.game.set_current_player(chosen_name)
                else:
                    # No teammates with cards; give up turn. At this point, remaining team must claim all remaining half-suits.
                    self.game.turnover()

                    while not self.game.game_over:
                        current_player = self.game.get_current_player()
                        must_claim = current_player.must_claim()
                        success, message = self.game.claim_half_suit(
                            current_player, must_claim['half_suit_name'], must_claim['assignment']
                        )
                        self.display_action_result(current_player, must_claim, message)

                        if self.game.game_over:
                            break

            # Ask Phase: current player chooses an action 
            current_player = self.game.get_current_player()
            action = current_player.choose_ask_action()
            
            if action.get('type') == 'ask':
                success, card = self.game.ask_for_card(
                    current_player, action['target_name'], action['card']
                )
                # Broadcast ask result to all players
                ask_result = AskResult(
                    asker_name=current_player.name,
                    target_name=action['target_name'],
                    card=action['card'],
                    success=success,
                )
                for p in self.game.players:
                    p.receive_ask_broadcast(ask_result)

                if success:
                    result = f"{action['target_name']} gave {card} to {current_player.name}"
                    # Turn stays with asker if successful
                else:
                    result = f"{action['target_name']} doesn't have {action['card']}"
                    # Turn passes to the person who was asked
                    self.game.set_current_player(action['target_name'])
            else:
                # Pass or any non-ask action: advance turn
                result = "No action taken"
                self.game.turnover()

            self.display_action_result(current_player, action, result)    
        
        # Game over
        if self.game.game_over:
            print("\n" + "=" * 60)
            print("GAME OVER!")
            print(f"Team {self.game.winner} wins with {self.game.team_points[self.game.winner]} points!")
            print(f"Final score: Team 0: {self.game.team_points[0]}, Team 1: {self.game.team_points[1]}")
            print("=" * 60)
        else:
            print("\n" + "=" * 60)
            print(f"Game ended after {turn_count} turns")
            print(f"Final score: Team 0: {self.game.team_points[0]}, Team 1: {self.game.team_points[1]}")
            print("=" * 60)
