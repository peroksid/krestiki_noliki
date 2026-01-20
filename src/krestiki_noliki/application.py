import logging
import random
from abc import abstractmethod
from datetime import datetime, timezone
from typing import NewType, Protocol, Callable, Self
from uuid import UUID, uuid4
from enum import IntEnum, auto
from fastapi import APIRouter, FastAPI, status
from pydantic import BaseModel, ValidationError, field_validator, model_validator

from .version import MAJOR as major_version

logger = logging.getLogger(__name__)

# start domain
# value objects
GameId = NewType("GameId", UUID)


class SquareValue(BaseModel):
    x: int
    y: int

    @field_validator("x", mode="after")
    def x_in_range(cls, value: int) -> int:
        possible = 0, 1, 2
        if value not in possible:
            raise ValidationError(f"Square.x {value} not in {possible}")
        return value

    @field_validator("y", mode="after")
    def y_in_range(cls, value: int) -> int:
        possible = 0, 1, 2
        if value not in possible:
            raise ValidationError(f"Square.y {value} not in {possible}")
        return value


class Bot:
    SIDE = 3

    def make_move(self, squares: list[SquareValue]) -> SquareValue:
        """return random square which is not taken"""
        (x, y) = random.choice(
            list(
                {(x, y) for x in range(Bot.SIDE) for y in range(Bot.SIDE)}
                - set((s.x, s.y) for s in squares)
            )
        )
        return SquareValue(x=x, y=y)


class UserMarker(IntEnum):
    ONE = auto()
    TWO = auto()


class Field:
    SIDE = 3
    CAPACITY = SIDE * SIDE
    field = list[list[UserMarker | None]]

    def __init__(self):
        self.field = [[None] * Field.SIDE for _ in range(Field.SIDE)]

    def solve(self, squares: list[SquareValue]):
        self.fill_with_user_markers(squares)
        no_squares_left = len(squares) == Field.CAPACITY
        match self.find_winning_marker(), no_squares_left:
            case None, True:
                return GameOutcome(tie=True, over=True)
            case None, False:
                return GameOutcome()
            case UserMarker.ONE, _:
                return GameOutcome(user_wins=True, over=True)
            case UserMarker.TWO, _:
                return GameOutcome(bot_wins=True, over=True)

    def fill_with_user_markers(self, squares: list[SquareValue]):
        user_marker = UserMarker.ONE
        for s in squares:
            self.field[s.x][s.y] = user_marker
            user_marker = (
                UserMarker.TWO if user_marker == UserMarker.ONE else UserMarker.ONE
            )

    def find_winning_marker(self) -> UserMarker | None:
        rows = (
            [self.field[i] for i in range(Field.SIDE)]
            + [[self.field[i][j] for i in range(Field.SIDE)] for j in range(Field.SIDE)]
            + [
                [self.field[i][i] for i in range(Field.SIDE)],
                [self.field[i][Field.SIDE - 1 - i] for i in range(Field.SIDE)],
            ]
        )
        for user_marker in UserMarker.ONE, UserMarker.TWO:
            if any(all(user_marker == s for s in row) for row in rows):
                return user_marker
        return None


class GameOutcome(BaseModel):
    user_wins: bool = False
    bot_wins: bool = False
    tie: bool = False
    over: bool = False

    @model_validator(mode="after")
    def check_constraints(self) -> Self:
        if not self.over and any([self.user_wins, self.bot_wins, self.tie]):
            raise ValidationError(
                f"Game is not over but an outcome is truthy: {self.model_dump()}"
            )
        if self.over:
            if not any([self.user_wins, self.bot_wins, self.tie]):
                raise ValidationError(
                    f"Game is over but no outcome is truthy: {self.model_dump()}"
                )
            if any(
                [
                    all([self.user_wins, self.bot_wins]),
                    all([self.bot_wins, self.tie]),
                    all([self.tie, self.user_wins]),
                ]
            ):
                raise ValidationError(
                    f"Game is over but two outcomes are truthy at the same time: {self.model_dump()}"
                )
        return self


class ModelError(Exception): ...


# entities
class GameEntity(BaseModel):
    game_id: GameId
    created_at: datetime
    over: bool = False
    finished_at: datetime | None = None
    user_won: bool | None = None
    moves: list[SquareValue] = []

    def from_move(self, square_value: SquareValue):
        if self.over:
            raise ModelError(
                f"Move can not be made because the game is over {self.model_dump()}"
            )
        if square_value in self.moves:
            raise ModelError(
                f"Move can not be made because the square {square_value} is taken already"
            )

        return self.attempt_into_over(square_value)

    def attempt_into_over(self, square_value):
        moves = (self.moves or []) + [square_value]
        game_update = {"moves": moves}
        outcome = Field().solve(moves)
        if outcome.over:
            game_update.update(
                {"over": True, "finished_at": utcnow(), "user_won": outcome.user_wins}
            )
        return self.model_copy(update=game_update)


class Repo(Protocol):
    @abstractmethod
    def create_game(self) -> GameEntity:
        """return new game entity with new game_id and at created_at; the entity is saved to storage before return"""

    @abstractmethod
    def get_game_by_id(self, game_id: GameId) -> GameEntity:
        """load game by id"""

    class DoesNotExist(Exception): ...

    @abstractmethod
    def save_game(self, game: GameEntity):
        """save game"""

    @abstractmethod
    def list_games(self) -> list[GameEntity]:
        """in chronological order"""


class RepoUsingMemory(Repo):
    games: dict[GameId, GameEntity]

    def __init__(self):
        """repo storing in memory for testing"""
        self.games = {}

    def create_game(self) -> GameEntity:
        game_id = GameId(uuid4())
        assert game_id not in self.games
        self.games[game_id] = GameEntity(game_id=game_id, created_at=utcnow())
        return self.games[game_id]

    def get_game_by_id(self, game_id: GameId) -> GameEntity:
        if game_id not in self.games:
            raise Repo.DoesNotExist(
                f"Game entity with game_id {game_id} does not exist"
            )
        return self.games[game_id]

    def get_only_game_in_storage(self) -> GameEntity:
        """use in tests"""
        assert len(self.games) == 1
        return list(self.games.values())[0]

    def save_game(self, game: GameEntity):
        """save game"""
        self.games[game.game_id] = game

    def list_games(self) -> list[GameEntity]:
        return list(self.games.values())


class Logic:
    """game logic which uses swappable repo for storage"""

    repo: Repo

    def __init__(self, repo: Repo):
        self.repo = repo

    def create_game(self) -> GameEntity:
        return self.repo.create_game()

    def get_moves_after_making_move(
        self, game_id: GameId, square_value_factory: Callable[[], SquareValue]
    ) -> list[SquareValue]:
        user_square_value = square_value_factory()
        game = self.repo.get_game_by_id(game_id)
        game_with_user_move = game.from_move(user_square_value)
        if not game_with_user_move.over:
            bot_square_value = Bot().make_move(game_with_user_move.moves)
            game_with_bot_move = game_with_user_move.from_move(bot_square_value)
            result_game = game_with_bot_move
        else:
            result_game = game_with_user_move
        self.repo.save_game(result_game)
        return result_game.moves

    def list_moves(self, game_id: GameId) -> list[SquareValue]:
        game = self.repo.get_game_by_id(game_id)
        return game.moves or []

    def list_games(self) -> list[GameEntity]:
        return list(sorted(self.repo.list_games(), key=lambda ge: ge.created_at))


# end domain


# start DTO
class Square(BaseModel):
    x: int
    y: int

    def to_value(self) -> SquareValue:
        return SquareValue(x=self.x, y=self.y)

    @classmethod
    def from_value(cls, square_value: SquareValue) -> "Square":
        return Square(x=square_value.x, y=square_value.y)


class Game(BaseModel):
    game_id: GameId
    created_at: datetime

    @classmethod
    def from_entity(cls, game_entity: GameEntity):
        return cls(game_id=game_entity.game_id, created_at=game_entity.created_at)


class Board(BaseModel):
    squares: list[Square]


# end DTO


def utcnow():
    return datetime.now(timezone.utc)


def build_games_router(logic: Logic):
    router = APIRouter(prefix="/games")

    @router.post("", status_code=status.HTTP_201_CREATED)
    async def create_game() -> Game:
        """
        Allows me to create a new game of Noughts and Crosses, and returns the game ID.
        """
        logger.info("create game")
        game_entity = logic.create_game()
        game_dto = Game.from_entity(game_entity)
        return game_dto

    @router.post("/{game_id}/moves", status_code=status.HTTP_201_CREATED)
    async def make_move(game_id: GameId, square: Square) -> Board:
        """
        make the next move by specifying the co-ordinates ... {"x": 1, "y": 1} would denote a move to the middle square
        """
        logger.info("make move")
        # pass lambda to avoid knowing about DTO in the logic; call it and get the value object which is validated on instantiation
        square_values = logic.get_moves_after_making_move(
            game_id=game_id, square_value_factory=lambda: square.to_value()
        )
        return Board(squares=[Square.from_value(s) for s in square_values])

    @router.get("/{game_id}/moves")
    async def list_moves(game_id: GameId) -> list[Square]:
        """view all moves in a game, chronologically ordered."""
        logger.info("list moves")
        return list(map(Square.from_value, logic.list_moves(game_id)))

    @router.get("")
    async def list_games() -> list[Game]:
        """view all games I have played, chronologically ordered."""
        logger.info("list games")
        game_entities = logic.list_games()
        return list(map(Game.from_entity, game_entities))

    return router


def build_app(logic: Logic):
    # TODO: use router, mount it to app under explicit version prefix
    games_router = build_games_router(logic)
    app = FastAPI()
    app.include_router(games_router, prefix=f"/v{major_version}")
    return app
