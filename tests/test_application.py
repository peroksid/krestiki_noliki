from krestiki_noliki.application import build_app, Logic, RepoUsingMemory

from fastapi.testclient import TestClient
from fastapi import status
from datetime import datetime
import time_machine
import pytest
from dataclasses import dataclass


@dataclass
class Context:
    repo: RepoUsingMemory
    client: TestClient


@pytest.fixture(scope="function")
def context():
    repo = RepoUsingMemory()
    logic = Logic(repo)
    app = build_app(logic)
    client = TestClient(app)
    yield Context(repo, client)
    print("called later", repo.games)


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_create_game_status_code(context):
    response = context.client.post("/v1/games")
    assert response.status_code == status.HTTP_201_CREATED


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_create_game_response_data(context):
    response = context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    assert response.json() == {
        "game_id": str(game_entity.game_id),
        "created_at": game_entity.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_make_move_status_code(context):
    context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    response = context.client.post(
        f"/v1/games/{str(game_entity.game_id)}/moves", json={"x": 1, "y": 1}
    )
    assert response.status_code == status.HTTP_201_CREATED


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_make_move_response_data(context):
    context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    response = context.client.post(
        f"/v1/games/{str(game_entity.game_id)}/moves", json={"x": 1, "y": 1}
    )
    game_entity = context.repo.get_only_game_in_storage()
    assert response.json() == {"squares": [d.model_dump() for d in game_entity.moves]}


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_moves_status_code(context):
    context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    response = context.client.get(f"/v1/games/{str(game_entity.game_id)}/moves")
    assert response.status_code == status.HTTP_200_OK


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_moves_response_data(context):
    context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    context.client.post(
        f"/v1/games/{str(game_entity.game_id)}/moves", json={"x": 1, "y": 1}
    )
    game_entity = context.repo.get_only_game_in_storage()

    response = context.client.get(f"/v1/games/{str(game_entity.game_id)}/moves")
    assert response.json() == [sv.model_dump() for sv in game_entity.moves]


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_games_status_code(context):
    response = context.client.get("/v1/games")
    assert response.status_code == status.HTTP_200_OK


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_games_response_data(context):
    context.client.post("/v1/games")
    game_entity = context.repo.get_only_game_in_storage()
    response = context.client.get("/v1/games")
    assert response.json() == [
        {
            "game_id": str(game_entity.game_id),
            "created_at": game_entity.created_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
    ]
