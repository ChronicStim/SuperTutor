import unittest

from app import create_app
from app.models import db


class APITestCase(unittest.TestCase):
    def setUp(self):
        self.app = create_app()
        self.app.config.update(
            TESTING=True,
            SQLALCHEMY_DATABASE_URI="sqlite://",
        )
        with self.app.app_context():
            db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        with self.app.app_context():
            db.session.remove()
            db.drop_all()

    def test_signup_login_and_generate_questions(self):
        signup = self.client.post("/api/auth/signup", json={"email": "a@b.com", "password": "secret"})
        self.assertEqual(signup.status_code, 201)

        login = self.client.post("/api/auth/login", json={"email": "a@b.com", "password": "secret"})
        self.assertEqual(login.status_code, 200)
        token = login.get_json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        create_session = self.client.post("/api/sessions", json={"subject": "Algebra II"}, headers=headers)
        self.assertEqual(create_session.status_code, 201)
        session_id = create_session.get_json()["id"]

        syllabus = self.client.post(f"/api/sessions/{session_id}/syllabus", headers=headers)
        self.assertEqual(syllabus.status_code, 200)
        topics = syllabus.get_json()["syllabus"][:2]

        generated = self.client.post(
            f"/api/sessions/{session_id}/questions/generate",
            json={"topics": topics, "minimum": 10},
            headers=headers,
        )
        self.assertEqual(generated.status_code, 201)

        questions = self.client.get(f"/api/sessions/{session_id}/questions", headers=headers)
        self.assertEqual(questions.status_code, 200)
        self.assertGreaterEqual(len(questions.get_json()), 10)


if __name__ == "__main__":
    unittest.main()
