import os
import logging
import requests
from core.config_manager import load_config


class JiraService:
    """
    Centralized Jira REST API service layer.
    Production-safe implementation with session reuse,
    centralized error handling, and structured responses.
    """

    def __init__(self, base_url, username=None, password=None):
        self.base_url = base_url.rstrip("/")

        if username and password:
            self.username = username
            self.password = password
        else:
            config = load_config()
            self.username = config.get("username") if config else None
            self.password = config.get("password") if config else None

        self.session = requests.Session()

        if self.username and self.password:
            self.session.auth = (self.username, self.password)


    # ======================================================
    # Centralized Request Handler
    # ======================================================

    def _request(self, method, endpoint, **kwargs):
        """
        Centralized HTTP request handler.
        Handles errors, logging, and response validation.
        """
        url = f"{self.base_url}{endpoint}"

        try:
            response = self.session.request(
                method=method,
                url=url,
                timeout=30,
                **kwargs
            )

            response.raise_for_status()
            return response

        except requests.exceptions.HTTPError as e:
            logging.error(f"HTTP Error: {e} | Response: {response.text}")
            return None

        except requests.exceptions.RequestException as e:
            logging.error(f"Request failed: {e}")
            return None

    # ======================================================
    # Authentication
    # ======================================================

    def validate_login(self):
        if not self.username or not self.password:
            return False

        response = self._request("GET", "/rest/api/3/myself")
        return response is not None

    # ======================================================
    # Get Projects
    # ======================================================

    def get_user_projects(self):
        response = self._request("GET", "/rest/api/3/project")
        return response.json() if response else []

    # ======================================================
    # Get Issues for Project
    # ======================================================

    def get_project_issues(self, project_key):
        params = {
            "jql": f'project="{project_key}" AND issuetype = Bug ORDER BY created DESC',
            "fields": ["key", "issuetype"],
            "maxResults": 50
        }

        response = self._request(
            "GET",
            "/rest/api/3/search/jql",
            params=params
        )

        if response:
            return response.json().get("issues", [])

        return []

    # ======================================================
    # Create Simple Bug
    # ======================================================

    def create_bug(self, project_key, summary):

        payload = {
            "fields": {
                "project": {"key": project_key},
                "summary": summary,
                "issuetype": {"name": "Bug"}
            }
        }

        response = self._request(
            "POST",
            "/rest/api/3/issue",
            json=payload
        )

        return response.json().get("key") if response else None

    # ======================================================
    # Create Full Bug (ADF structured description)
    # ======================================================

    def create_bug_full(self, project_key, form_data):

        steps_lines = form_data.get("description", "").split("\n")
        expected_text = form_data.get("expected", "")
        actual_text = form_data.get("actual", "")

        adf_content = []

        # Steps Header
        adf_content.append({
            "type": "paragraph",
            "content": [
                {"type": "text", "text": "Steps to Reproduce:", "marks": [{"type": "strong"}]}
            ]
        })

        # Steps List
        step_items = []
        for line in steps_lines:
            clean_line = line.strip()
            if clean_line:
                step_items.append({
                    "type": "listItem",
                    "content": [{
                        "type": "paragraph",
                        "content": [{"type": "text", "text": clean_line}]
                    }]
                })

        if step_items:
            adf_content.append({
                "type": "orderedList",
                "content": step_items
            })

        # Expected Result
        if expected_text:
            adf_content.extend([
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Expected Result:", "marks": [{"type": "strong"}]}
                    ]
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": expected_text}
                    ]
                }
            ])

        # Actual Result
        if actual_text:
            adf_content.extend([
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": "Actual Result:", "marks": [{"type": "strong"}]}
                    ]
                },
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": actual_text}
                    ]
                }
            ])

        fields = {
            "project": {"key": project_key},
            "summary": form_data.get("summary", "Automation detected issue"),
            "description": {
                "type": "doc",
                "version": 1,
                "content": adf_content
            },
            "issuetype": {"name": "Bug"}
        }

        # Optional Fields
        if form_data.get("due_date"):
            fields["duedate"] = form_data["due_date"]

        if form_data.get("assignee"):
            fields["assignee"] = {"id": form_data["assignee"]}

        if form_data.get("reporter"):
            fields["reporter"] = {"id": form_data["reporter"]}

        if form_data.get("priority"):
            fields["priority"] = {"name": form_data["priority"]}

        payload = {"fields": fields}

        response = self._request(
            "POST",
            "/rest/api/3/issue",
            json=payload
        )

        return response.json().get("key") if response else None

    # ======================================================
    # Get Assignable Users
    # ======================================================

    def get_project_users(self, project_key):

        response = self._request(
            "GET",
            "/rest/api/3/user/assignable/search",
            params={"project": project_key}
        )

        return response.json() if response else []

    # ======================================================
    # Get Current User
    # ======================================================

    def get_current_user(self):
        response = self._request("GET", "/rest/api/3/myself")
        return response.json() if response else None

    # ======================================================
    # Get Active Sprint
    # ======================================================

    def get_active_sprint(self, project_key):

        board_response = self._request(
            "GET",
            "/rest/agile/1.0/board",
            params={"projectKeyOrId": project_key}
        )

        if not board_response:
            return "No Active Sprint"

        boards = board_response.json().get("values", [])
        if not boards:
            return "No Active Sprint"

        board_id = boards[0]["id"]

        sprint_response = self._request(
            "GET",
            f"/rest/agile/1.0/board/{board_id}/sprint",
            params={"state": "active"}
        )

        if sprint_response:
            sprints = sprint_response.json().get("values", [])
            if sprints:
                return sprints[0]["name"]

        return "No Active Sprint"

    # ======================================================
    # Attach File to Issue
    # ======================================================

    def attach_file(self, issue_key, file_path):

        endpoint = f"/rest/api/3/issue/{issue_key}/attachments"

        headers = {
            "X-Atlassian-Token": "no-check"
        }

        try:
            with open(file_path, "rb") as f:
                response = self.session.post(
                    f"{self.base_url}{endpoint}",
                    headers=headers,
                    files={"file": f},
                    timeout=30
                )

            response.raise_for_status()
            return True

        except Exception as e:
            logging.error(f"Attachment Error: {e}")
            return False

    # ======================================================
    # Get Priorities
    # ======================================================

    def get_priorities(self):
        response = self._request("GET", "/rest/api/3/priority")
        return response.json() if response else []
    
    def add_comment(self, issue_key, comment):
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}/comment"

        payload = {
            "body": {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": comment
                            }
                        ]
                    }
                ]
            }
        }

        response = self.session.post(url, json=payload)

        if response.status_code not in [200, 201]:
            raise Exception(f"Failed to add comment: {response.text}")


    def transition_issue(self, issue_key, transition_name):
        # Get available transitions first
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}/transitions"

        response = self.session.get(url)

        if response.status_code != 200:
            raise Exception(f"Failed to fetch transitions: {response.text}")

        transitions = response.json().get("transitions", [])

        transition_id = None

        for t in transitions:
            if t["name"].upper() == transition_name.upper():
                transition_id = t["id"]
                break

        if not transition_id:
            raise Exception(f"Transition '{transition_name}' not found.")

        transition_payload = {
            "transition": {
                "id": transition_id
            }
        }

        transition_response = self.session.post(
            url,
            json=transition_payload
        )

        if transition_response.status_code not in [200, 204]:
            raise Exception(f"Failed to transition issue: {transition_response.text}")
        
    def get_issue_status(self, issue_key):
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}"
        response = self.session.get(url)

        if response.status_code != 200:
            raise Exception(f"Failed to fetch issue: {response.text}")

        return response.json()["fields"]["status"]["name"]
    
    def add_attachment(self, issue_key, file_path):
        url = f"{self.base_url}/rest/api/3/issue/{issue_key}/attachments"

        headers = {
            "X-Atlassian-Token": "no-check"
        }

        with open(file_path, "rb") as f:
            files = {
                "file": (os.path.basename(file_path), f)
            }

            response = self.session.post(
                url,
                headers=headers,
                files=files,
                timeout=30
            )

        if response.status_code not in [200, 201]:
            raise Exception(f"Failed to upload attachment: {response.text}")