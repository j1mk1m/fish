# Fish Card Game

An implementation of the Fish card game with a modular architecture and multiple player strategies.

## Game Rules

- **Players**: 6 players split into 2 teams of 3 (players alternate: Team 0 = players 0, 2, 4; Team 1 = players 1, 3, 5)
- **Deck**: 54 cards (52 standard deck + 2 distinguishable jokers)
- **Half-Suits**: Cards are organized into 9 half-suits:
  - Low suits: 2-7 of each suit (4 suits × 6 cards = 24 cards)
  - High suits: 9-Ace of each suit (4 suits × 6 cards = 24 cards)
  - Special: 4 eights + 2 jokers (6 cards)
- **Dealing**: Each player receives 9 cards randomly
- **Goal**: Collect more half-suits than the other team (first to 5 wins)

### Turn Rules

1. On your turn, you can ask an opponent for a specific card
2. You can only ask for cards in half-suits where you already have at least one card
3. If the opponent has the card, they must give it to you, and you continue your turn
4. If the opponent doesn't have the card, the turn passes to them
5. Any player can declare/claim a half-suit at any time by stating which team member has each card
6. If a claim is correct, the claiming team gets the point
7. If a claim is incorrect, the other team gets the point
8. Game ends when a team reaches 5 points

## Project Structure

```
fish/
├── cards.py      # Card, HalfSuit, and deck creation
├── game.py       # GameState and game logic
├── player.py     # Player base class and strategies
├── interface.py  # User interface for the game
├── main.py       # Entry point
└── README.md     # This file
```

## Player Strategies

- **RandomPlayer**: Makes random valid moves
- **GreedyPlayer**: Prioritizes claiming half-suits and asks for cards needed to complete half-suits
- **HumanPlayer**: Interactive player controlled by user input

## Usage

### Basic Usage

Run with all random players (default):
```bash
python main.py
```

### Custom Player Types

Specify player types as command-line arguments:
```bash
python main.py random greedy random greedy random greedy
```

Or interactively:
```bash
python main.py
# Then enter: random greedy random greedy random greedy
```

### Player Type Options

- `random`: Random valid moves
- `greedy`: Greedy strategy (prioritizes claims)
- `human`: Interactive human player

## Example Game Flow

1. Game starts, cards are dealt
2. Player 1 (Team 0) asks Player 2 (Team 1) for a card
3. If successful, Player 1 continues asking
4. If unsuccessful, turn passes to Player 2
5. Players can claim half-suits when their team has all cards
6. Game continues until one team reaches 5 points

## Architecture

The code is designed with a clean separation of concerns:

- **cards.py**: Pure data structures, no game logic
- **game.py**: Game state management, independent of UI and player strategies
- **player.py**: Strategy pattern for different AI behaviors
  - Players only know their own hand and receive broadcasted information about asks
  - Players cannot access other players' hands or full game state
  - All asks are broadcasted to all players so they can track information
- **interface.py**: Separates UI from game logic
- **main.py**: Simple entry point that ties everything together

### Player Interface

Players implement two main methods:
- `wants_to_claim()`: Called before each turn to check if the player wants to claim a half-suit (only called for players on the current team)
- `choose_ask_action()`: Called when it's the player's turn to choose an action (ask for a card or pass)

Players receive information through:
- `receive_ask_broadcast()`: Called whenever any ask occurs in the game
- `ask_history`: List of all asks that have occurred (for tracking)

This makes it easy to:
- Add new player strategies (inherit from `Player` and implement the abstract methods)
- Change the UI (modify `interface.py` or create a new one)
- Test game logic independently
- Extend game rules
- Implement players that track information from ask history to make better decisions

