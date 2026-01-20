from krestiki_noliki.application import build_app

from fastapi.testclient import TestClient
from fastapi import status
from datetime import datetime
import time_machine


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_create_game_status_code():
    app = build_app()
    client = TestClient(app)
    response = client.post("/v1/games")
    assert response.status_code == status.HTTP_201_CREATED


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_create_game_response_data():
    app = build_app()
    client = TestClient(app)
    response = client.post("/v1/games")
    assert response.json() == {
        "game_id": "30c70571-63ce-4bae-9e1d-1ce4d4da4e40",
        "created_at": "1970-01-01T01:00:00Z",
    }


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_make_move_status_code():
    app = build_app()
    client = TestClient(app)
    response = client.post(
        "/v1/games/30c70571-63ce-4bae-9e1d-1ce4d4da4e40/moves", json={"x": 1, "y": 1}
    )
    assert response.status_code == status.HTTP_201_CREATED


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_make_move_response_data():
    app = build_app()
    client = TestClient(app)
    response = client.post(
        "/v1/games/30c70571-63ce-4bae-9e1d-1ce4d4da4e40/moves", json={"x": 1, "y": 1}
    )
    assert response.json() == {"squares": [{"x": 1, "y": 1}]}


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_moves_status_code():
    app = build_app()
    client = TestClient(app)
    response = client.get("v1/games/30c70571-63ce-4bae-9e1d-1ce4d4da4e40/moves")
    assert response.status_code == status.HTTP_200_OK


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_moves_response_data():
    app = build_app()
    client = TestClient(app)
    response = client.get("/v1/games/30c70571-63ce-4bae-9e1d-1ce4d4da4e40/moves")
    assert response.json() == [
        {"square": {"x": 1, "y": 1}, "created_at": "1970-01-01T01:00:00Z"},
        {"square": {"x": 0, "y": 0}, "created_at": "1970-01-01T01:00:00Z"},
    ]


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_games_status_code():
    app = build_app()
    client = TestClient(app)
    response = client.get("/v1/games")
    assert response.status_code == status.HTTP_200_OK


@time_machine.travel(datetime.fromtimestamp(0), tick=False)
def test_list_games_response_data():
    app = build_app()
    client = TestClient(app)
    response = client.get("/v1/games")
    assert response.json() == [
        {
            "game_id": "30c70571-63ce-4bae-9e1d-1ce4d4da4e40",
            "created_at": "1970-01-01T01:00:00Z",
        }
    ]
