// Small behaviors the strict CSP keeps out of inline handlers. Delegated on
// document, so content swapped in by htmx works without re-binding.

// <button data-dialog-open="id"> opens <dialog id="id"> as a modal.
document.addEventListener("click", (event) => {
  const opener = event.target.closest("[data-dialog-open]");
  if (opener) {
    document.getElementById(opener.dataset.dialogOpen)?.showModal();
  }
});

// <dialog data-open-on-load> opens on page load (e.g. to show form errors).
document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("dialog[data-open-on-load]").forEach((dialog) => dialog.showModal());
});

// [data-stepper] with [data-step="±n"] buttons around a number input; the
// change event lets an hx-trigger="change" form save the new value.
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-stepper] [data-step]");
  if (!button) return;
  const input = button.closest("[data-stepper]").querySelector("input[type=number]");
  const before = input.value;
  if (Number(button.dataset.step) > 0) input.stepUp();
  else input.stepDown();
  if (input.value !== before) input.dispatchEvent(new Event("change", { bubbles: true }));
});

// form[data-picker-add] (ingredient picker): the arrow keys move between the
// search field and the suggestion buttons; Enter on a button adds it.
document.addEventListener("keydown", (event) => {
  if (event.key !== "ArrowDown" && event.key !== "ArrowUp") return;
  const form = event.target.closest?.("form[data-picker-add]");
  if (!form) return;
  const stops = [form.querySelector("input[type=search]"), ...form.querySelectorAll("ul button")];
  const next = stops.indexOf(event.target) + (event.key === "ArrowDown" ? 1 : -1);
  if (next < 0 || next >= stops.length) return;
  event.preventDefault();
  stops[next].focus();
});

// form[data-picker-add] (ingredient picker): after an ingredient was added,
// empty the search field and the suggestions and keep typing in the field.
document.addEventListener("htmx:after:request", (event) => {
  const form = event.target;
  if (!form.matches?.("form[data-picker-add]")) return;
  if (event.detail.ctx.response?.status !== 200) return; // 204: already in the list
  const input = form.querySelector("input[type=search]");
  input.value = "";
  form.querySelector("ul").replaceChildren();
  input.focus();
});
