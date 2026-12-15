#!/usr/bin/env python3
"""Kanboard client for the `kanboard` skill. Credentials are read from a file and never printed."""
import argparse
import base64
import json
import os
import subprocess
import sys
import urllib.error
import urllib.request

ENV_FILE = os.path.expanduser("~/.config/kanboard.env")
PROJECTS_FILE = os.path.expanduser("~/.config/kanboard/projects.json")


def settings():
    try:
        with open(PROJECTS_FILE) as handle:
            return json.load(handle)
    except FileNotFoundError:
        sys.exit(f"Missing {PROJECTS_FILE}")


def repository():
    for command in (["git", "remote", "get-url", "origin"], ["git", "rev-parse", "--show-toplevel"]):
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode == 0:
            return result.stdout.strip()
    return os.getcwd()


def credentials():
    values = {}
    try:
        with open(ENV_FILE) as handle:
            for line in handle:
                key, separator, value = line.strip().removeprefix("export ").partition("=")
                if separator:
                    values[key.strip()] = value.strip().strip("\"'")
        return values["KANBOARD_USER"], values["KANBOARD_TOKEN"]
    except (FileNotFoundError, KeyError):
        sys.exit(f"{ENV_FILE} must define KANBOARD_USER and KANBOARD_TOKEN")


def call(method, **params):
    basic = base64.b64encode(":".join(credentials()).encode()).decode()
    request = urllib.request.Request(
        settings()["url"],
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": method, "params": params}).encode(),
        headers={"Authorization": "Basic " + basic, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            body = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"HTTP {error.code} on {method}")
    if "error" in body:
        sys.exit(f"API error on {method}: {body['error'].get('message')}")
    return body["result"]


def project_id(args):
    if args.project:
        return args.project
    project = settings()["projects"].get(repository())
    if not project:
        sys.exit("NOT_REGISTERED: " + repository())
    return project["id"]


def names(method, key, project):
    return {int(row["id"]): row[key] for row in call(method, project_id=project)}


def find(names_by_id, wanted, kind):
    matches = [i for i, name in names_by_id.items() if wanted.lower() in name.lower()]
    if len(matches) != 1:
        sys.exit(f"{kind} '{wanted}' matches {len(matches)}. Options: {', '.join(names_by_id.values())}")
    return matches[0]


def tasks_of(project, statuses=(1,)):
    return [task for status in statuses for task in call("getAllTasks", project_id=project, status_id=status)]


def task_of(project, wanted):
    matches = [
        task
        for task in tasks_of(project, (1, 0))
        if (task.get("reference") or "").lower() == wanted.lower() or str(task["id"]) == wanted.lstrip("#")
    ]
    if len(matches) != 1:
        sys.exit(f"Card '{wanted}' matches {len(matches)} in project {project}")
    return matches[0]


def print_tasks(project, tasks):
    columns = names("getColumns", "title", project)
    lanes = names("getAllSwimlanes", "name", project)
    users = call("getProjectUsers", project_id=project) or {}
    for task in sorted(tasks, key=lambda t: (int(t["column_id"]), t.get("reference") or "")):
        print(
            columns.get(int(task["column_id"])),
            task.get("reference") or f"#{task['id']}",
            task["title"],
            users.get(str(task["owner_id"]), "-"),
            lanes.get(int(task["swimlane_id"]), ""),
            "open" if int(task["is_active"]) else "closed",
            sep=" | ",
        )


def run(args):
    if args.command == "config":
        project = settings()["projects"].get(repository())
        print(json.dumps(project, ensure_ascii=False, indent=2) if project else "NOT_REGISTERED: " + repository())
        return
    if args.command == "projects":
        for project in call("getMyProjects"):
            print(project["id"], project["name"])
        return

    project = project_id(args)
    if args.command == "columns":
        print(*names("getColumns", "title", project).values(), sep="\n")
    elif args.command == "mine":
        me = int(call("getMe")["id"])
        print_tasks(project, [t for t in tasks_of(project) if int(t["owner_id"]) == me])
    elif args.command == "list":
        tasks = tasks_of(project, (0,) if args.closed else (1,))
        if args.lane:
            lane = find(names("getAllSwimlanes", "name", project), args.lane, "Lane")
            tasks = [t for t in tasks if int(t["swimlane_id"]) == lane]
        print_tasks(project, tasks)
    elif args.command == "show":
        task = task_of(project, args.card)
        print_tasks(project, [task])
        print("points:", task.get("score"), "| estimated:", task.get("time_estimated"), "| spent:", task.get("time_spent"))
        print(task.get("description") or "(no description)")
        for comment in call("getAllComments", task_id=int(task["id"])):
            print(f"- {comment.get('username')}: {comment['comment']}")
    elif args.command == "move":
        task = task_of(project, args.card)
        column = find(names("getColumns", "title", project), args.column, "Column")
        done = call(
            "moveTaskPosition",
            project_id=project,
            task_id=int(task["id"]),
            column_id=column,
            position=1,
            swimlane_id=int(task["swimlane_id"]),
        )
        print("moved" if done else "not moved")
    elif args.command == "assign":
        task = task_of(project, args.card)
        done = call("updateTask", id=int(task["id"]), owner_id=int(call("getMe")["id"]))
        print("assigned" if done else "not assigned")
    elif args.command == "time":
        task = task_of(project, args.card)
        subtasks = call("getAllSubtasks", task_id=int(task["id"])) or []
        # The board replaces the card totals with the sum of its subtasks.
        if not subtasks and float(task.get("time_spent") or 0) > 0:
            sys.exit(f"The card already has {task['time_spent']}h typed by hand; adding a subtask would replace it")
        created = call(
            "createSubtask",
            task_id=int(task["id"]),
            title=args.title,
            user_id=int(call("getMe")["id"]),
            time_spent=args.hours,
            time_estimated=0 if subtasks else float(task.get("time_estimated") or 0),
            status=2,
        )
        print("logged" if created else "not logged")
    elif args.command == "comment":
        task = task_of(project, args.card)
        created = call("createComment", task_id=int(task["id"]), user_id=int(call("getMe")["id"]), content=args.text)
        print("commented" if created else "not commented")
    elif args.command == "close":
        task = task_of(project, args.card)
        print("closed" if call("closeTask", task_id=int(task["id"])) else "not closed")
    elif args.command == "create":
        params = {
            "project_id": project,
            "title": args.title,
            "column_id": find(names("getColumns", "title", project), args.column, "Column"),
            "description": args.description,
            "tags": args.tag,
        }
        if args.lane:
            params["swimlane_id"] = find(names("getAllSwimlanes", "name", project), args.lane, "Lane")
        if args.ref:
            params["reference"] = args.ref
        if args.mine:
            params["owner_id"] = int(call("getMe")["id"])
        print("created", call("createTask", **params) or "nothing")


def parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--project", type=int, help="board id, for a repository that is not registered")
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    def add(name):
        return commands.add_parser(name, parents=[common])

    for name in ("config", "projects", "columns", "mine"):
        add(name)
    listing = add("list")
    listing.add_argument("--lane")
    listing.add_argument("--closed", action="store_true")
    add("show").add_argument("card")
    move = add("move")
    move.add_argument("card")
    move.add_argument("column")
    comment = add("comment")
    comment.add_argument("card")
    comment.add_argument("text")
    add("close").add_argument("card")
    add("assign").add_argument("card")
    time = add("time")
    time.add_argument("card")
    time.add_argument("hours", type=float)
    time.add_argument("--title", default="Desarrollo")
    create = add("create")
    create.add_argument("title")
    create.add_argument("--column", required=True)
    create.add_argument("--lane")
    create.add_argument("--ref")
    create.add_argument("--description", default="")
    create.add_argument("--tag", action="append", default=[])
    create.add_argument("--mine", action="store_true")
    return root


if __name__ == "__main__":
    run(parser().parse_args())
