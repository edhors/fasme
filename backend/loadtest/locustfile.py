"""Chat load: each simulated user logs in, then asks a question every 1-3 s."""
import itertools
import random

from locust import HttpUser, between, task

from common import PASSWORD, USERS

QUESTIONS = ["How do I file an expense claim?", "What is the annual leave rule?",
             "When are invoices approved?", "How is overtime paid?",
             "What is the password policy?", "How are customer refunds handled?"]
_ids = itertools.cycle(USERS)


class ChatUser(HttpUser):
    wait_time = between(1, 3)

    def on_start(self):
        r = self.client.post("/auth/login", json={"user_id": next(_ids), "password": PASSWORD})
        r.raise_for_status()
        self.client.headers["Authorization"] = f"Bearer {r.json()['access_token']}"

    @task
    def ask(self):
        with self.client.post("/chat", json={"message": random.choice(QUESTIONS)},
                              catch_response=True) as r:
            if r.status_code != 200:
                r.failure(f"HTTP {r.status_code}")
            elif not r.json()["sources"]:
                r.failure("no sources returned")
