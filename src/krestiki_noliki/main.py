import uvicorn
from .application import Logic, RepoUsingMemory, build_app


def main() -> None:
    repo = RepoUsingMemory()
    logic = Logic(repo)
    app = build_app(logic)
    uvicorn.run(app)
