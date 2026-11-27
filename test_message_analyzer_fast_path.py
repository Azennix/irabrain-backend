
from brain.memory.message_analyzer import MessageAnalyzer


class DummyLLM:
    """Fail if the fast-path test unexpectedly calls the LLM."""

    def generate_structured(self, **kwargs):
        raise AssertionError(
            "Fast path unexpectedly called the LLM!"
        )


def main():
    analyzer = MessageAnalyzer(DummyLLM())

    tests = [
        # English greetings
        ("Hi bro", True),
        ("Good morning", True),
        ("How are you?", True),

        # English farewells and gratitude
        ("Bye bro", True),
        ("Thanks a lot!", True),
        ("I am sorry", True),

        # Telugu transliteration
        ("Ela unnav bro?", True),
        ("Bagunnava?", True),
        ("Dhanyavadalu", True),

        # Must use the existing full analyzer
        ("Continue my project", False),
        ("What did we discuss yesterday?", False),
        ("Build a website", False),
        ("Delete my account", False),
        ("Okay", False),
        ("Yes", False),
        ("I want to build a startup", False),
    ]

    passed = 0

    print("\nIRABRAIN FAST-PATH TESTS")
    print("=" * 65)

    for message, expected_fast_path in tests:
        try:
            result = analyzer._try_fast_path(message)

            actual_fast_path = result is not None

            if actual_fast_path != expected_fast_path:
                print(f"FAIL  | {message}")
                print(
                    f"        Expected fast path: "
                    f"{expected_fast_path}, "
                    f"got: {actual_fast_path}"
                )
                continue

            if result is not None:
                # Verify essential result fields.
                assert result.requires_memory_retrieval is True
                assert result.should_enter_memory_pipeline is False
                assert result.requires_llm is True

                # Verify language metadata.
                if message in {
                    "Ela unnav bro?",
                    "Bagunnava?",
                    "Dhanyavadalu",
                }:
                    assert result.language == "te"
                    assert result.is_transliterated is True

            print(f"PASS  | {message}")
            passed += 1

        except Exception as exc:
            print(f"FAIL  | {message}")
            print(f"        {type(exc).__name__}: {exc}")

    print("=" * 65)
    print(f"RESULT: {passed}/{len(tests)} tests passed")

    if passed != len(tests):
        raise SystemExit(1)

    print("All fast-path tests passed.")


if __name__ == "__main__":
    main()

