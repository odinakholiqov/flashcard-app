from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse

from .models import Card

MISSING_BOXES = (0, 6, 99)


class CardMoveTests(TestCase):
    def assert_moves(self, start, solved, expected):
        card = Card.objects.create(question="Q", answer="A", box=start)
        card.move(solved)
        card.refresh_from_db()
        self.assertEqual(card.box, expected)

    def test_solved_card_goes_up_one_box(self):
        self.assert_moves(start=2, solved=True, expected=3)

    def test_unsolved_card_goes_back_to_first_box(self):
        self.assert_moves(start=3, solved=False, expected=1)

    def test_solved_card_in_last_box_stays_there(self):
        self.assert_moves(start=5, solved=True, expected=5)


class CardListPageTests(TestCase):
    def test_lists_cards_from_all_boxes(self):
        Card.objects.create(question="First question", answer="A", box=1)
        Card.objects.create(question="Fourth question", answer="A", box=4)

        response = self.client.get(reverse("card-list"))

        self.assertContains(response, "First question")
        self.assertContains(response, "Fourth question")


class CardCreatePageTests(TestCase):
    def test_shows_empty_form(self):
        response = self.client.get(reverse("card-create"))

        self.assertContains(response, "Create New Card")
        self.assertContains(response, 'name="question"')
        self.assertContains(response, 'name="answer"')
        self.assertContains(response, 'name="box"')

    def test_saves_card_and_returns_to_create_page(self):
        response = self.client.post(
            reverse("card-create"),
            {"question": "New question", "answer": "New answer", "box": 2},
        )

        self.assertRedirects(response, reverse("card-create"))
        card = Card.objects.get()
        self.assertEqual(
            (card.question, card.answer, card.box),
            ("New question", "New answer", 2),
        )


class CardEditPageTests(TestCase):
    def setUp(self):
        self.card = Card.objects.create(
            question="Old question", answer="Old answer", box=3
        )
        self.url = reverse("card-update", args=[self.card.pk])

    def test_shows_form_filled_with_card(self):
        response = self.client.get(self.url)

        self.assertContains(response, "Edit Card")
        self.assertContains(response, 'value="Old question"')
        self.assertContains(response, 'value="Old answer"')
        self.assertContains(
            response, '<option value="3" selected>3</option>', html=True
        )

    def test_saves_changes_and_returns_to_card_list(self):
        response = self.client.post(
            self.url,
            {"question": "New question", "answer": "New answer", "box": 4},
        )

        self.assertRedirects(response, reverse("card-list"))
        # get() also proves that the edit did not create a second card.
        card = Card.objects.get()
        self.assertEqual(
            (card.pk, card.question, card.answer, card.box),
            (self.card.pk, "New question", "New answer", 4),
        )


class BoxPageTests(TestCase):
    def setUp(self):
        self.card = Card.objects.create(
            question="Question in box", answer="A", box=2
        )
        self.url = reverse("box", args=[2])

    def test_shows_only_cards_in_that_box_with_answer_buttons(self):
        Card.objects.create(question="Question elsewhere", answer="A", box=4)

        response = self.client.get(self.url)

        self.assertContains(response, "Question in box")
        self.assertNotContains(response, "Question elsewhere")
        self.assertContains(
            response,
            f'<input type="hidden" name="card_id" value="{self.card.pk}">',
            count=2,
            html=True,
        )
        for solved in ("True", "False"):
            self.assertContains(
                response,
                f'<input type="hidden" name="solved" value="{solved}">',
                count=1,
                html=True,
            )

    def test_shows_one_card_from_box_with_several_cards(self):
        self.card.delete()
        cards = [
            Card.objects.create(question="Question A", answer="Answer A", box=2),
            Card.objects.create(question="Question B", answer="Answer B", box=2),
            Card.objects.create(question="Question C", answer="Answer C", box=2),
        ]
        Card.objects.create(
            question="Question elsewhere", answer="Answer elsewhere", box=4
        )

        for shown in cards:
            with self.subTest(shown=shown.question):
                with patch("cards.views.random.choice", return_value=shown) as choice:
                    response = self.client.get(self.url)

                self.assertCountEqual(choice.call_args.args[0], cards)
                self.assertContains(response, "<article", count=1)
                self.assertContains(response, shown.question, count=1)
                for other in cards:
                    if other != shown:
                        self.assertNotContains(response, other.question)
                self.assertNotContains(response, "Question elsewhere")
                self.assertContains(response, "<mark>3</mark> Cards left in box.")
                self.assertContains(
                    response,
                    (
                        "<details><summary>Reveal Answer</summary>"
                        f"<p>{shown.answer}</p></details>"
                    ),
                    count=1,
                    html=True,
                )
                self.assertContains(response, shown.answer, count=1)
                self.assertContains(
                    response,
                    f'<input type="hidden" name="card_id" value="{shown.pk}">',
                    count=2,
                    html=True,
                )

    def test_answer_shows_remaining_card_then_empty_box(self):
        for solved in ("True", "False"):
            with self.subTest(solved=solved):
                Card.objects.all().delete()
                answered = Card.objects.create(
                    question="Answered question", answer="A1", box=2
                )
                remaining = Card.objects.create(
                    question="Remaining question", answer="A2", box=2
                )

                response = self.client.post(
                    self.url,
                    {"card_id": answered.pk, "solved": solved},
                    follow=True,
                )

                self.assertRedirects(response, self.url)
                self.assertContains(response, "<mark>1</mark> Card left in box.")
                self.assertContains(response, "Remaining question", count=1)
                self.assertNotContains(response, "Answered question")

                response = self.client.post(
                    self.url,
                    {"card_id": remaining.pk, "solved": solved},
                    follow=True,
                )

                self.assertRedirects(response, self.url)
                self.assertContains(response, "<mark>0</mark> Cards left in box.")
                self.assertNotContains(response, "<article")

    def assert_answer_moves_card(self, solved, expected_box):
        # The view redirects to the referer, which browsers send as a full URL.
        box_page = f"http://testserver{self.url}"

        response = self.client.post(
            self.url,
            {"card_id": self.card.pk, "solved": solved},
            HTTP_REFERER=box_page,
        )

        self.assertRedirects(response, box_page)
        self.card.refresh_from_db()
        self.assertEqual(self.card.box, expected_box)
        self.assertNotContains(self.client.get(self.url), "Question in box")

    def test_known_answer_moves_card_up(self):
        self.assert_answer_moves_card(solved="True", expected_box=3)

    def test_unknown_answer_moves_card_to_first_box(self):
        self.assert_answer_moves_card(solved="False", expected_box=1)

    def assert_answer_without_referer_returns_to_box(self, solved, expected_box):
        with patch.object(
            Card, "move", autospec=True, side_effect=Card.move
        ) as move:
            response = self.client.post(
                self.url, {"card_id": self.card.pk, "solved": solved}
            )

        self.assertRedirects(response, self.url)
        move.assert_called_once()
        self.card.refresh_from_db()
        self.assertEqual(self.card.box, expected_box)

    def test_known_answer_without_referer_returns_to_box(self):
        self.assert_answer_without_referer_returns_to_box(
            solved="True", expected_box=3
        )

    def test_unknown_answer_without_referer_returns_to_box(self):
        self.assert_answer_without_referer_returns_to_box(
            solved="False", expected_box=1
        )

    def test_repeated_known_answer_moves_card_only_once(self):
        box_page = f"http://testserver{self.url}"
        for _ in range(2):
            response = self.client.post(
                self.url,
                {"card_id": self.card.pk, "solved": "True"},
                HTTP_REFERER=box_page,
            )
            self.assertRedirects(response, box_page)

        self.card.refresh_from_db()
        self.assertEqual(self.card.box, 3)

    def test_unknown_answer_from_old_box_page_is_ignored(self):
        box_page = f"http://testserver{self.url}"
        response = self.client.post(
            self.url,
            {"card_id": self.card.pk, "solved": "True"},
            HTTP_REFERER=box_page,
        )
        self.assertRedirects(response, box_page)

        response = self.client.post(
            self.url,
            {"card_id": self.card.pk, "solved": "False"},
            HTTP_REFERER=box_page,
        )

        self.assertRedirects(response, box_page)
        self.card.refresh_from_db()
        self.assertEqual(self.card.box, 3)

    def test_ignored_answer_without_referer_returns_to_box(self):
        self.client.post(self.url, {"card_id": self.card.pk, "solved": "True"})
        response = self.client.post(
            self.url, {"card_id": self.card.pk, "solved": "True"}
        )

        self.assertRedirects(response, self.url)
        self.card.refresh_from_db()
        self.assertEqual(self.card.box, 3)

    def assert_first_saved_answer_wins(self, saved, late, expected_box):
        original_move = Card.move

        def move_after_other_answer(card, solved):
            # Both requests have read box 2 here; the other one saves first.
            with patch.object(Card, "move", original_move):
                self.client.post(
                    self.url, {"card_id": self.card.pk, "solved": saved}
                )
            return original_move(card, solved)

        with patch.object(
            Card, "move", autospec=True, side_effect=move_after_other_answer
        ) as move:
            response = self.client.post(
                self.url, {"card_id": self.card.pk, "solved": late}
            )

        move.assert_called_once()
        self.assertRedirects(response, self.url)
        self.card.refresh_from_db()
        self.assertEqual(self.card.box, expected_box)

    def test_overlapping_unknown_answer_keeps_saved_known_answer(self):
        self.assert_first_saved_answer_wins(
            saved="True", late="False", expected_box=3
        )

    def test_overlapping_known_answer_keeps_saved_unknown_answer(self):
        self.assert_first_saved_answer_wins(
            saved="False", late="True", expected_box=1
        )

    def test_answer_at_missing_box_is_not_found_and_keeps_card(self):
        for number in MISSING_BOXES:
            for solved in ("True", "False"):
                with self.subTest(box=number, solved=solved):
                    response = self.client.post(
                        reverse("box", args=[number]),
                        {"card_id": self.card.pk, "solved": solved},
                    )

                    self.assertEqual(response.status_code, 404)
                    self.card.refresh_from_db()
                    self.assertEqual(self.card.box, 2)


class EmptyBoxPageTests(TestCase):
    def test_shows_zero_cards_and_no_question_or_buttons(self):
        Card.objects.create(
            question="Question elsewhere", answer="Answer elsewhere", box=4
        )

        response = self.client.get(reverse("box", args=[2]))

        self.assertContains(response, "<mark>0</mark> Cards left in box.")
        for absent in (
            "Question elsewhere",
            "<article",
            "<details",
            'name="card_id"',
            'type="submit"',
        ):
            with self.subTest(absent=absent):
                self.assertNotContains(response, absent)


class BoxNumberTests(TestCase):
    def assert_box_status(self, number, expected):
        response = self.client.get(reverse("box", args=[number]))
        self.assertEqual(response.status_code, expected)

    def test_missing_boxes_are_not_found(self):
        for number in MISSING_BOXES:
            with self.subTest(box=number):
                self.assert_box_status(number, 404)

    def test_valid_boxes_open_with_and_without_cards(self):
        for number in range(1, 6):
            with self.subTest(box=number, cards=0):
                self.assert_box_status(number, 200)

            Card.objects.create(question="Q", answer="A", box=number)
            with self.subTest(box=number, cards=1):
                self.assert_box_status(number, 200)

    def test_valid_numbers_come_from_boxes(self):
        with patch("cards.models.BOXES", range(2, 6)):
            self.assert_box_status(1, 404)
            self.assert_box_status(2, 200)
