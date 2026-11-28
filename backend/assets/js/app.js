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
