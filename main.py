"""
Main entry point for the Fish card game.
"""

from game import GameState
from player import RandomPlayer, GreedyPlayer, HumanPlayer
from interface import GameInterface
from typing import List, Optional


def create_players(player_types: List[str], names: Optional[List[str]] = None) -> List:
    """
    Create a list of players.
    
    Args:
        player_types: List of player types ('random', 'greedy', 'human')
        names: Optional list of names (defaults to Player1, Player2, etc.)
    
    Returns:
        List of Player objects
    """
    if names is None:
        names = [f"Player{i+1}" for i in range(len(player_types))]
    
    players = []
    for ptype, name in zip(player_types, names):
        if ptype == 'random':
            players.append(RandomPlayer(name))
        elif ptype == 'greedy':
            players.append(GreedyPlayer(name))
        elif ptype == 'human':
            players.append(HumanPlayer(name))
        else:
            raise ValueError(f"Unknown player type: {ptype}")
    
    return players


def main():
    """Main function to run the game."""
    import sys
    
    print("Fish Card Game")
    print("=" * 60)
    print("\nPlayer types:")
    print("  - random: Makes random valid moves")
    print("  - greedy: Prioritizes claims and asks for needed cards")
    print("  - human: Interactive player")
    print("\nYou can specify player types as command-line arguments:")
    print("  python main.py random greedy random greedy random greedy")
    print("  (6 players total, alternating teams)")
    print("\nOr press Enter to use default (all random players)")
    
    user_input = input("\nEnter player types (space-separated) or press Enter: ").strip()
    
    if user_input:
        player_types = user_input.split()
        if len(player_types) != 6:
            print("Error: Must specify exactly 6 player types")
            return
    else:
        # Default: all random players
        player_types = ['random'] * 6
    
    # Create players
    names = [f"Player{i+1}" for i in range(6)]
    players = create_players(player_types, names)
    
    # Create game
    game = GameState(players)
    
    # Create interface
    interface = GameInterface(game)
    
    # Run game
    interface.run_game()


if __name__ == "__main__":
    main()

