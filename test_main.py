
import sqlite3

import pytest
from fastapi.testclient import TestClient
import app.main as main

@pytest.fixture
def client(tmp_path, monkeypatch):
    # Give each test a separate, temporary database.
    test_database = tmp_path / "test_issueflow.db"
    monkeypatch.setattr(main, "DATABASE", str(test_database))
    monkeypatch.setattr(main, "EVIDENCE_STORAGE_DIR", tmp_path / "evidence")

    # Create the tasks table in the temporary database.
    main.init_db()

    with TestClient(main.app) as test_client:
        yield test_client
def create_test_issue(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    issue = client.post(
        "/issues",
        json={
            "workspace_id": workspace.json()["id"],
            "title": "Projector failure",
            "description": "The projector keeps shutting down.",
            "category": "Equipment",
            "priority": "Medium"
        }
    )

    return issue.json()["id"]


def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to IssueFlow!"}


def test_get_tasks_initially_empty(client):
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_create_task(client):
    response = client.post("/tasks", json={"title": "Learn FastAPI"})

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "title": "Learn FastAPI",
        "status": "To Do",
        "priority": "Medium",
        "due_date": None
    }


def test_create_task_strips_extra_spaces(client):
    response = client.post(
        "/tasks",
        json={"title": "  Learn SQLite  "}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Learn SQLite"


def test_empty_title_rejected(client):
    response = client.post("/tasks", json={"title": ""})
    assert response.status_code == 422


def test_spaces_only_title_rejected(client):
    response = client.post("/tasks", json={"title": "   "})
    assert response.status_code == 422


def test_invalid_status_rejected(client):
    response = client.put("/tasks/1", json={"status": "Banana"})
    assert response.status_code == 422


def test_update_task_status(client):
    created = client.post(
        "/tasks",
        json={"title": "Finish Java assignment"}
    )
    task_id = created.json()["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"status": "In Progress"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "In Progress"


def test_update_missing_task(client):
    response = client.put(
        "/tasks/999",
        json={"status": "Done"}
    )

    assert response.status_code == 404


def test_delete_task(client):
    created = client.post(
        "/tasks",
        json={"title": "Temporary task"}
    )
    task_id = created.json()["id"]

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Task deleted successfully"
    }

    remaining_tasks = client.get("/tasks")
    assert remaining_tasks.json() == []


def test_delete_missing_task(client):
    response = client.delete("/tasks/999")
    assert response.status_code == 404



def test_create_task_with_high_priority(client):
    response = client.post(
        "/tasks",
        json={"title": "Submit project", "priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"


def test_create_task_with_low_priority(client):
    response = client.post(
        "/tasks",
        json={"title": "Organize notes", "priority": "Low"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "Low"


def test_invalid_priority_rejected(client):
    response = client.post(
        "/tasks",
        json={"title": "Submit project", "priority": "Urgent"}
    )

    assert response.status_code == 422


def test_update_task_priority(client):
    created = client.post(
        "/tasks",
        json={"title": "Finish project", "priority": "Low"}
    )
    task_id = created.json()["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={"priority": "High"}
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "High"
    assert response.json()["status"] == "To Do"


def test_update_priority_preserves_status(client):
    created = client.post(
        "/tasks",
        json={"title": "Study DSA"}
    )
    task_id = created.json()["id"]

    client.put(
        f"/tasks/{task_id}",
        json={"status": "In Progress"}
    )

    response = client.put(
        f"/tasks/{task_id}",
        json={"priority": "Low"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "In Progress"
    assert response.json()["priority"] == "Low"


def test_empty_update_rejected(client):
    created = client.post(
        "/tasks",
        json={"title": "Study Java"}
    )
    task_id = created.json()["id"]

    response = client.put(
        f"/tasks/{task_id}",
        json={}
    )

    assert response.status_code == 422


def test_create_workspace(client):
    response = client.post(
        "/workspaces",
        json={"name": "ABC Organisation"}
    )

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["name"] == "ABC Organisation"


def test_create_workspace_strips_spaces(client):
    response = client.post(
        "/workspaces",
        json={"name": "  Design Agency  "}
    )

    assert response.status_code == 200
    assert response.json()["name"] == "Design Agency"


def test_create_workspace_rejects_blank_name(client):
    response = client.post(
        "/workspaces",
        json={"name": "   "}
    )

    assert response.status_code == 422

def test_create_issue(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    workspace_id = workspace.json()["id"]

    response = client.post(
        "/issues",
        json={
            "workspace_id": workspace_id,
            "title": "Projector not functioning",
            "description": "The projector repeatedly shuts down.",
            "category": "Equipment",
            "priority": "High"
        }
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Projector not functioning"
    assert response.json()["priority"] == "High"
    assert response.json()["status"] == "Open"


def test_create_issue_with_default_priority(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    response = client.post(
        "/issues",
        json={
            "workspace_id": workspace.json()["id"],
            "title": "Internet connection problem"
        }
    )

    assert response.status_code == 200
    assert response.json()["priority"] == "Medium"
    assert response.json()["status"] == "Open"


def test_create_issue_with_invalid_workspace(client):
    response = client.post(
        "/issues",
        json={
            "workspace_id": 999,
            "title": "Test issue"
        }
    )

    assert response.status_code == 404


def test_create_issue_rejects_blank_title(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    response = client.post(
        "/issues",
        json={
            "workspace_id": workspace.json()["id"],
            "title": "   "
        }
    )

    assert response.status_code == 422


def test_create_issue_rejects_invalid_priority(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    response = client.post(
        "/issues",
        json={
            "workspace_id": workspace.json()["id"],
            "title": "Test issue",
            "priority": "Urgent"
        }
    )

    assert response.status_code == 422

def test_get_workspace_issues(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    workspace_id = workspace.json()["id"]

    client.post(
        "/issues",
        json={
            "workspace_id": workspace_id,
            "title": "Projector failure"
        }
    )

    response = client.get(
        f"/workspaces/{workspace_id}/issues"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Projector failure"


def test_get_workspace_issues_not_found(client):
    response = client.get("/workspaces/999/issues")

    assert response.status_code == 404


def test_get_individual_issue(client):
    workspace = client.post(
        "/workspaces",
        json={"name": "Test Organisation"}
    )

    issue = client.post(
        "/issues",
        json={
            "workspace_id": workspace.json()["id"],
            "title": "Internet failure"
        }
    )

    issue_id = issue.json()["id"]

    response = client.get(f"/issues/{issue_id}")

    assert response.status_code == 200
    assert response.json()["title"] == "Internet failure"
    assert response.json()["id"] == issue_id


def test_get_individual_issue_not_found(client):
    response = client.get("/issues/999")

    assert response.status_code == 404

def test_update_issue_fields(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={
            "status": "Investigating",
            "priority": "High"
        }
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Investigating"
    assert response.json()["priority"] == "High"
    assert response.json()["title"] == "Projector failure"


def test_update_issue_title(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"title": "Projector requires replacement"}
    )

    assert response.status_code == 200
    assert response.json()["title"] == "Projector requires replacement"


def test_update_missing_issue(client):
    response = client.put(
        "/issues/999",
        json={"status": "Investigating"}
    )

    assert response.status_code == 404


def test_empty_issue_update_rejected(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={}
    )

    assert response.status_code == 422


def test_blank_issue_title_rejected(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"title": "   "}
    )

    assert response.status_code == 422


@pytest.mark.parametrize("field,value", [
    ("priority", "Urgent"),
    ("status", "Banana"),
    ("status", "Closed")
])
def test_invalid_issue_update_rejected(client, field, value):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={field: value}
    )

    assert response.status_code == 422

def test_open_issue_can_move_to_investigating(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Investigating"


def test_open_issue_cannot_move_directly_to_resolved(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Resolved"}
    )

    assert response.status_code == 400
    assert "Cannot change status" in response.json()["detail"]


def test_investigating_issue_can_move_to_resolved(client):
    issue_id = create_test_issue(client)

    client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Resolved"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"


def test_resolved_issue_can_return_to_investigating(client):
    issue_id = create_test_issue(client)

    client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    client.put(
        f"/issues/{issue_id}",
        json={"status": "Resolved"}
    )

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Investigating"


def test_investigating_issue_can_move_to_action_required(client):
    issue_id = create_test_issue(client)
    client.put(f"/issues/{issue_id}", json={"status": "Investigating"})

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Action Required"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Action Required"


def test_action_required_issue_can_return_to_investigating(client):
    issue_id = create_test_issue(client)
    client.put(f"/issues/{issue_id}", json={"status": "Investigating"})
    client.put(f"/issues/{issue_id}", json={"status": "Action Required"})

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Investigating"


def test_action_required_issue_can_move_to_resolved(client):
    issue_id = create_test_issue(client)
    client.put(f"/issues/{issue_id}", json={"status": "Investigating"})
    client.put(f"/issues/{issue_id}", json={"status": "Action Required"})

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Resolved"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Resolved"


def test_resolved_issue_can_move_to_verified(client):
    issue_id = create_test_issue(client)
    client.put(f"/issues/{issue_id}", json={"status": "Investigating"})
    client.put(f"/issues/{issue_id}", json={"status": "Resolved"})

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Verified"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Verified"


def test_verified_issue_is_terminal(client):
    issue_id = create_test_issue(client)
    client.put(f"/issues/{issue_id}", json={"status": "Investigating"})
    client.put(f"/issues/{issue_id}", json={"status": "Resolved"})
    client.put(f"/issues/{issue_id}", json={"status": "Verified"})

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    assert response.status_code == 400
    assert "Cannot change status" in response.json()["detail"]


def test_issue_cannot_skip_investigation(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Action Required"}
    )

    assert response.status_code == 400


def test_same_status_update_is_allowed(client):
    issue_id = create_test_issue(client)

    response = client.put(
        f"/issues/{issue_id}",
        json={"status": "Open"}
    )

    assert response.status_code == 200
    assert response.json()["status"] == "Open"


def test_filter_issues_by_status(client):
    issue_id = create_test_issue(client)

    client.put(
        f"/issues/{issue_id}",
        json={"status": "Investigating"}
    )

    workspace_id = 1

    response = client.get(
        f"/workspaces/{workspace_id}/issues?status=Investigating"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["status"] == "Investigating"


def test_status_filter_returns_empty_list_when_no_matches(client):
    create_test_issue(client)

    response = client.get(
        "/workspaces/1/issues?status=Resolved"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_status_filter_is_rejected(client):
    response = client.get(
        "/workspaces/1/issues?status=SomethingInvalid"
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid status"


def test_workspace_issues_without_filter_still_works(client):
    create_test_issue(client)

    response = client.get("/workspaces/1/issues")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_create_investigation(client):
    issue_id = create_test_issue(client)

    response = client.post(
        f"/issues/{issue_id}/investigations",
        json={
            "notes": "Checked the projector power supply.",
            "finding": "Power cable is damaged.",
            "possible_cause": "Wear and tear."
        }
    )

    assert response.status_code == 200
    assert response.json()["issue_id"] == issue_id
    assert response.json()["notes"] == "Checked the projector power supply."
    assert response.json()["finding"] == "Power cable is damaged."


def test_create_investigation_for_missing_issue(client):
    response = client.post(
        "/issues/9999/investigations",
        json={"notes": "Checked the equipment."}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Issue not found"


def test_investigation_requires_notes(client):
    issue_id = create_test_issue(client)

    response = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "   "}
    )

    assert response.status_code == 422


def test_issue_can_have_multiple_investigations(client):
    issue_id = create_test_issue(client)

    first = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "Checked the power supply."}
    )

    second = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "Inspected the cooling fan."}
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["id"] != second.json()["id"]
    assert first.json()["issue_id"] == second.json()["issue_id"]


def test_get_issue_investigations(client):
    issue_id = create_test_issue(client)

    client.post(
        f"/issues/{issue_id}/investigations",
        json={
            "notes": "Checked the power supply.",
            "finding": "Power cable is damaged.",
            "possible_cause": "Wear and tear."
        }
    )

    response = client.get(
        f"/issues/{issue_id}/investigations"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["issue_id"] == issue_id
    assert response.json()[0]["notes"] == "Checked the power supply."


def test_get_issue_investigations_returns_empty_list(client):
    issue_id = create_test_issue(client)

    response = client.get(
        f"/issues/{issue_id}/investigations"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_investigations_for_missing_issue(client):
    response = client.get(
        "/issues/9999/investigations"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Issue not found"


def test_get_multiple_investigations_in_order(client):
    issue_id = create_test_issue(client)

    client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "First investigation."}
    )

    client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "Second investigation."}
    )

    response = client.get(
        f"/issues/{issue_id}/investigations"
    )

    records = response.json()

    assert response.status_code == 200
    assert len(records) == 2
    assert records[0]["notes"] == "First investigation."
    assert records[1]["notes"] == "Second investigation."


def test_get_individual_investigation(client):
    issue_id = create_test_issue(client)

    created = client.post(
        f"/issues/{issue_id}/investigations",
        json={
            "notes": "Inspected the projector.",
            "finding": "The cooling fan is blocked.",
            "possible_cause": "Dust accumulation."
        }
    )

    investigation_id = created.json()["id"]

    response = client.get(
        f"/investigations/{investigation_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == investigation_id
    assert response.json()["issue_id"] == issue_id
    assert response.json()["finding"] == "The cooling fan is blocked."


def test_get_missing_investigation(client):
    response = client.get("/investigations/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Investigation record not found"


def test_individual_investigation_returns_correct_record(client):
    issue_id = create_test_issue(client)

    first = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "First inspection."}
    )

    second = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "Second inspection."}
    )

    first_id = first.json()["id"]

    response = client.get(
        f"/investigations/{first_id}"
    )

    assert response.status_code == 200
    assert response.json()["notes"] == "First inspection."
    assert response.json()["id"] != second.json()["id"]


def create_test_investigation(client):
    issue_id = create_test_issue(client)
    response = client.post(
        f"/issues/{issue_id}/investigations",
        json={"notes": "Inspecting evidence."}
    )
    return response.json()["id"]


@pytest.mark.parametrize(
    "filename,content,file_type",
    [
        ("inspection.png", b"\x89PNG\r\n\x1a\n" + b"test image data", "image/png"),
        ("inspection.jpg", b"\xff\xd8\xff" + b"test image data", "image/jpeg"),
        ("inspection.jpeg", b"\xff\xd8\xff" + b"test image data", "image/jpeg"),
        ("report.pdf", b"%PDF-1.7 test document", "application/pdf"),
    ]
)
def test_upload_investigation_evidence(client, filename, content, file_type):
    investigation_id = create_test_investigation(client)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={"file": (filename, content, "application/octet-stream")}
    )

    assert response.status_code == 200
    metadata = response.json()
    assert metadata["investigation_id"] == investigation_id
    assert metadata["original_filename"] == filename
    assert metadata["file_type"] == file_type
    assert metadata["file_size"] == len(content)
    assert metadata["stored_filename"] != "inspection.png"
    assert (main.EVIDENCE_STORAGE_DIR / metadata["stored_filename"]).read_bytes() == content

    listing = client.get(
        f"/investigations/{investigation_id}/evidence"
    )
    assert listing.status_code == 200
    assert listing.json() == [metadata]


def test_upload_uses_safe_generated_filename(client):
    investigation_id = create_test_investigation(client)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={
            "file": (
                "../../outside.png",
                b"\x89PNG\r\n\x1a\n" + b"test image data",
                "image/png"
            )
        }
    )

    assert response.status_code == 200
    stored_filename = response.json()["stored_filename"]
    assert "/" not in stored_filename
    assert "\\" not in stored_filename
    assert (main.EVIDENCE_STORAGE_DIR / stored_filename).is_file()


def test_upload_removes_file_when_metadata_save_fails(client):
    investigation_id = create_test_investigation(client)
    with sqlite3.connect(main.DATABASE) as connection:
        connection.execute("""
            CREATE TRIGGER reject_evidence_insert
            BEFORE INSERT ON evidence
            BEGIN
                SELECT RAISE(FAIL, 'forced metadata failure');
            END
        """)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={
            "file": (
                "inspection.png",
                b"\x89PNG\r\n\x1a\n" + b"test image data",
                "image/png"
            )
        }
    )

    assert response.status_code == 500
    assert list(main.EVIDENCE_STORAGE_DIR.iterdir()) == []


def test_upload_investigation_evidence_rejects_empty_file(client):
    investigation_id = create_test_investigation(client)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={"file": ("empty.png", b"", "image/png")}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Evidence file is empty"


def test_upload_investigation_evidence_rejects_unsupported_content(client):
    investigation_id = create_test_investigation(client)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={"file": ("notes.txt", b"not an image", "text/plain")}
    )

    assert response.status_code == 415


def test_upload_investigation_evidence_rejects_extension_content_mismatch(client):
    investigation_id = create_test_investigation(client)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={"file": ("photo.jpg", b"%PDF-1.7 test", "image/jpeg")}
    )

    assert response.status_code == 415
    assert response.json()["detail"] == "File extension does not match its content"


def test_upload_investigation_evidence_rejects_oversized_file(client):
    investigation_id = create_test_investigation(client)
    content = b"\x89PNG\r\n\x1a\n" + b"x" * (5 * 1024 * 1024)

    response = client.post(
        f"/investigations/{investigation_id}/evidence",
        files={"file": ("large.png", content, "image/png")}
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Evidence file exceeds the 5 MB limit"


def test_upload_investigation_evidence_rejects_missing_investigation(client):
    response = client.post(
        "/investigations/9999/evidence",
        files={"file": ("inspection.png", b"\x89PNG\r\n\x1a\n", "image/png")}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Investigation record not found"


def test_get_evidence_for_missing_investigation(client):
    response = client.get("/investigations/9999/evidence")

    assert response.status_code == 404
    assert response.json()["detail"] == "Investigation record not found"
