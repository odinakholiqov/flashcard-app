# cards/models.py

from django.db import models

NUM_BOXES = 5
BOXES = range(1, NUM_BOXES + 1)


class Card(models.Model):
    question = models.CharField(max_length=100)
    answer = models.CharField(max_length=100)
    box = models.IntegerField(
        choices=zip(BOXES, BOXES),
        default=BOXES[0],
    )
    date_created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.question

    def move(self, solved):
        new_box = self.box + 1 if solved else BOXES[0]

        if new_box in BOXES:
            # Another answer may have moved the card since it was read, so the
            # box is checked in the same statement that changes it.
            moved = Card.objects.filter(pk=self.pk, box=self.box).update(
                box=new_box
            )
            if moved:
                self.box = new_box

        return self
