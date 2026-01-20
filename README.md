This is REST API for playing popular Russian game "Krestiki-Noliki".
To find out more about the rules of the game one can watch 6:30 minute
long instructional [Двигатель прогресса](https://www.youtube.com/watch?v=mNmG6dmToEc).

It took me 5 hours to write this.

Development Instructions
===
Prerequisites: install Python 3.11 and uv
Test your changes: run `uv run pytest`
Run checks (on *nix): `./checks.sh`
 - linter
 - type checker
 - test runner
 - autoformatter

Run locally
===
Run `uv run krestiki-noliki`
Open [API docs](http://127.0.0.1:8000/docs)
Host and port can be configured via environment variables UVICORN_HOST and UVICORN_PORT.
The storage is in-process memory, wipes on restart.


Architecture
===
REST API path functions call methods on instance of class `Logic` which contain business-logic so to say. The instance of `Logic` has instance of `Repo` subslass injected into it. The subclass of Repo simply stores the games data as instance attribute but it'd be not complicated to implement subclass which stores the data in a relational DB or some other database.


Assumptions
===
- the user always starts making moves
- no other users in the system - all games belong to the user
- no authn/authz needed
- no alternative input interfaces - only REST API is used for the game
- production version needs persistence
- no API methods beyond the requested such as delete games, view stats or undo a move

Trade-Offs
===
If I had more time I would:
 - split the application into separate modules
 - test the logic more, I barely touched the happy path
 - use bdd to write more similar looking small tests
 - add monitoring
 - run logic instances in separate thread and exchange messages over a queue between them and FastAPI path functions