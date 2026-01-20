import logging

from datetime import datetime, timezone
from typing import NewType
from uuid import UUID

from fastapi import APIRouter, FastAPI, status
from pydantic import BaseModel

from .version import MAJOR as major_version


logger = logging.getLogger(__name__)


GameId = NewType("GameId", UUID)


class Square(BaseModel):
    x: int
    y: int


class Game(BaseModel):
    game_id: GameId
    created_at: datetime


class Move(BaseModel):
    square: Square
    created_at: datetime


class Board(BaseModel):
    squares: list[Square]


def utcnow():
    return datetime.now(timezone.utc)


def build_games_router():
    router = APIRouter(prefix="/games")

    @router.post("", status_code=status.HTTP_201_CREATED)
    async def create_game() -> Game:
        """
        Allows me to create a new game of Noughts and Crosses, and returns the game ID.
        """
        logger.info("create game")

        # TODO: call logic here
        return Game(
            game_id=GameId(UUID("30c70571-63ce-4bae-9e1d-1ce4d4da4e40")),
            created_at=utcnow(),
        )

    @router.post("/{game_id}/moves", status_code=status.HTTP_201_CREATED)
    async def make_move(game_id: GameId, square: Square) -> Board:
        """
        make the next move by specifying the co-ordinates ... {"x": 1, "y": 1} would denote a move to the middle square
        """
        logger.info("create game")
        # TODO: call logic here
        return Board(squares=[square])

    @router.get("/{game_id}/moves")
    async def list_moves(game_id: GameId) -> list[Move]:
        """view all moves in a game, chronologically ordered."""
        logger.info("list moves")
        # TODO: call logic here
        return [
            Move(square=Square(x=1, y=1), created_at=utcnow()),
            Move(square=Square(x=0, y=0), created_at=utcnow()),
        ]

    @router.get("")
    async def list_games() -> list[Game]:
        """view all games I have played, chronologically ordered."""
        logger.info("list games")
        # TODO: call logic here
        return [
            Game(
                game_id=GameId(UUID("30c70571-63ce-4bae-9e1d-1ce4d4da4e40")),
                created_at=utcnow(),
            )
        ]

    return router


def build_app():
    # TODO: use router, mount it to app under explicit version prefix
    games_router = build_games_router()
    app = FastAPI()
    app.include_router(games_router, prefix=f"/v{major_version}")
    return app
