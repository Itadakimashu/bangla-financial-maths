"""Demo page: type a Bangla financial question, see the model's working and its final answer.

    python -m app.demo                 # then open http://localhost:7860

Uses the prompt, settings and answer reader of the reported tests, and runs only on this computer.
"""

import argparse
import json
import re
from pathlib import Path
from threading import Event, Thread

import gradio as gr

from src.extract import extract_answer
from src.generator.build import PATHS, ROOT
from src.numerals import format_number
from src.prompts import user_message

ADAPTER = ROOT / "outputs" / "qlora_v5" / "adapter"
MAX_NEW_TOKENS = 3072
MAX_QUESTION_LENGTH = 1500  # characters; the longest test question has under 400
EXAMPLE_IDS = (  # practice questions, not test questions
    "vat_quantity-plain-00045-bn",
    "discount_coupon-grouped-00035-en",
    "cur_bank_fee-lakh_crore_words-00040-en",
    "ci_interest_only-plain-00045-en",
)
INTRO = """# Bangla financial maths
Ask a money question in Bangla: VAT, discount, profit, interest, currency, DPS or loan instalments.
Write every rate and period in the question.

**Do not use this for real financial decisions.** About 1 in 3 answers was wrong in our test, and DPS and
loan instalment answers were mostly wrong."""
CSS = "#answer textarea {font-size: 1.6rem; font-weight: 600}"
FONTS = ["Segoe UI", "Nirmala UI", "Noto Sans Bengali", "sans-serif"]  # all local, nothing is downloaded


def final_answer(question: str, response: str, truncated: bool) -> tuple[str, str]:
    """(answer in the digits of the question, warning or empty text)."""
    value, method = extract_answer(response)
    if value is None:
        return "", "The model gave no answer. Try writing the question another way."
    script = "bn" if re.search("[০-৯]", question) else "en"
    note = ""
    if truncated:
        note = "The reply was cut off because it was too long. This is only the last number in it."
    elif method != "final_line":
        note = "The model did not write a final answer line. This number may not be its answer."
    return format_number(value, script), note


def load_examples() -> list[str]:
    with open(PATHS["val"], encoding="utf-8") as file:
        questions = {row["id"]: row["question_bn"] for row in map(json.loads, file)}
    return [questions[example] for example in EXAMPLE_IDS]


class Model:
    def __init__(self, path: str):
        from unsloth import FastLanguageModel  # slow import, so only when needed
        import torch

        torch.cuda.set_per_process_memory_fraction(0.9)
        self.model, self.tokenizer = FastLanguageModel.from_pretrained(path, max_seq_length=6144, load_in_4bit=True)
        FastLanguageModel.for_inference(self.model)

    def stream(self, question: str):
        """Yield (reply so far, None), then (whole reply, was it cut off)."""
        import torch
        from transformers import StoppingCriteria, StoppingCriteriaList, TextIteratorStreamer

        cancelled = Event()

        class Cancelled(StoppingCriteria):
            def __call__(self, input_ids, scores, **kwargs):
                return torch.full((input_ids.shape[0],), cancelled.is_set(), device=input_ids.device)

        prompt = self.tokenizer.apply_chat_template(
            [user_message(question)], tokenize=False, add_generation_prompt=True, enable_thinking=False
        )
        inputs = self.tokenizer([prompt], return_tensors="pt", add_special_tokens=False).to("cuda")
        streamer = TextIteratorStreamer(self.tokenizer, skip_prompt=True, skip_special_tokens=True)
        outcome = {}

        def work():
            try:
                with torch.inference_mode():
                    output = self.model.generate(
                        **inputs, max_new_tokens=MAX_NEW_TOKENS, do_sample=False, streamer=streamer,
                        pad_token_id=self.tokenizer.pad_token_id,
                        stopping_criteria=StoppingCriteriaList([Cancelled()]),
                    )
                end_ids = self.model.generation_config.eos_token_id
                end_ids = set(end_ids if isinstance(end_ids, list) else [end_ids]) | {self.tokenizer.eos_token_id}
                outcome["truncated"] = output[0, -1].item() not in end_ids
            except Exception as error:
                outcome["error"] = error
                streamer.end()  # otherwise the page would wait forever

        thread = Thread(target=work)
        thread.start()
        text = ""
        try:
            for piece in streamer:
                text += piece
                yield text, None
            thread.join()
            if "error" in outcome:
                raise outcome["error"]
            yield text.strip(), outcome["truncated"]
        finally:  # also runs when the visitor presses Stop
            cancelled.set()
            thread.join()


def build_page(model: Model) -> gr.Blocks:
    def answer(question: str):
        question = question.strip()
        if not question:
            raise gr.Error("Write a question first.", print_exception=False)
        yield "", "", ""
        for text, truncated in model.stream(question):
            if truncated is None:
                yield text, "", ""
            else:
                yield text, *final_answer(question, text, truncated)

    with gr.Blocks(title="Bangla financial maths", analytics_enabled=False) as page:
        gr.Markdown(INTRO)
        question = gr.Textbox(label="Question", lines=4, max_length=MAX_QUESTION_LENGTH, placeholder="প্রশ্নটি বাংলায় লিখুন")
        with gr.Row():
            ask = gr.Button("Solve", variant="primary")
            stop = gr.Button("Stop")
        gr.Examples(load_examples(), question, label="Examples", cache_examples=False)
        final = gr.Textbox(label="Final answer (চূড়ান্ত উত্তর)", interactive=False, elem_id="answer")
        note = gr.Markdown()
        gr.Markdown("### Working")
        working = gr.Markdown(
            line_breaks=True,
            latex_delimiters=[
                {"left": "$$", "right": "$$", "display": True},
                {"left": "$", "right": "$", "display": False},
            ],
        )
        running = ask.click(answer, question, [working, final, note], api_name="answer", concurrency_limit=1)
        stop.click(None, cancels=[running])
    return page


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default=str(ADAPTER), help="saved adapter folder, or a model name")
    parser.add_argument("--port", type=int, default=7860)
    args = parser.parse_args()
    if args.model == str(ADAPTER) and not Path(args.model).exists():
        raise SystemExit("The fine-tuned model is not in outputs/. Train it first (see README) or give --model.")
    page = build_page(Model(args.model))
    page.queue().launch(
        server_name="127.0.0.1", server_port=args.port, share=False, css=CSS, theme=gr.themes.Default(font=FONTS)
    )


if __name__ == "__main__":
    main()
