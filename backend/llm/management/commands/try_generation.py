import asyncio
import time

from django.core.management.base import BaseCommand, CommandError

from accounts.models import User
from llm.schemas import ChatRequest, Done, GenerationRequest, Insufficient, RecipeReady
from llm.services import stream_answer, stream_generation
from pantry.models import ExcludedIngredient, PantryItem
from pantry.services import list_items


def request_for(user: User, wish: str, pantry_only: bool) -> GenerationRequest:
    budget = user.default_time_budget
    return GenerationRequest(
        wish=wish,
        language=user.language,
        pantry=[item.name for item in list_items(PantryItem, user)],
        pantry_only=pantry_only,
        excluded=[item.name for item in list_items(ExcludedIngredient, user)],
        diet=user.diet,
        servings=user.default_servings,
        max_minutes=None if budget == "any" else int(budget),
    )


class Command(BaseCommand):
    help = (
        "Generate one recipe batch for a user and print it as it streams; optionally "
        "ask a question about the first recipe (dev aid; counts against the daily limit)."
    )

    def add_arguments(self, parser):
        parser.add_argument("wish")
        parser.add_argument("--user", required=True, help="Email of the user whose data to use.")
        parser.add_argument("--pantry-only", action="store_true")
        parser.add_argument("--ask", help="A question about the first recipe, for the chat model.")

    def handle(self, *args, wish, user, pantry_only, ask, **options):
        try:
            owner = User.objects.get(email__iexact=user)
        except User.DoesNotExist as error:
            raise CommandError(f"No user {user}.") from error
        request = request_for(owner, wish, pantry_only)
        self.stdout.write(request.model_dump_json(indent=2))
        asyncio.run(self.run(owner, request, ask))

    async def run(self, user: User, request: GenerationRequest, ask: str | None) -> None:
        start = time.monotonic()
        recipes = []

        def elapsed() -> str:
            return f"[{time.monotonic() - start:5.1f}s]"

        async for event in stream_generation(user, request):
            match event:
                case RecipeReady(index=index, recipe=recipe):
                    recipes.append(recipe)
                    self.stdout.write(f"\n{elapsed()} Recipe {index + 1}: {recipe.title}")
                    self.stdout.write(recipe.model_dump_json(indent=2))
                case Insufficient(message=message):
                    self.stdout.write(f"\n{elapsed()} Insufficient pantry: {message}")
                case Done(input_tokens=tokens_in, output_tokens=tokens_out):
                    self.stdout.write(f"\n{elapsed()} Done: {tokens_in} in, {tokens_out} out")
        if not (ask and recipes):
            return

        chat = ChatRequest(
            recipe=recipes[0],
            question=ask,
            language=request.language,
            diet=request.diet,
            excluded=request.excluded,
        )
        start = time.monotonic()
        self.stdout.write(f"\nQuestion about {recipes[0].title}: {ask}\n")
        first = True
        async for piece in stream_answer(user, chat):
            if isinstance(piece, Done):
                self.stdout.write(
                    f"\n\n{elapsed()} Done: {piece.input_tokens} in, {piece.output_tokens} out"
                )
                continue
            if first:
                self.stdout.write(f"{elapsed()} first text")
                first = False
            self.stdout.write(piece, ending="")
