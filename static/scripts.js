/* JavaScript for Compass: progress buttons and delete confirmations. */

// Wait until the whole page has loaded, so every button and form exists
document.addEventListener("DOMContentLoaded", function() {

    /* The following function was generated with the help of Claude Code and then
       reviewed/modified by [names] to [describe what was changed, or "verify behavior"]. */
    /**
     * Shows an error at the top of the page.
     * Inputs: message (string).
     * Returns: nothing. Changes the #js-alert box.
     */
    function showAlert(message) {
        let box = document.querySelector("#js-alert");
        // textContent shows the message as plain text, so it can never run as HTML
        box.textContent = message;
        box.classList.remove("d-none");
    }

    /* The following function was generated with the help of Claude Code and then
       reviewed/modified by [names] to [describe what was changed, or "verify behavior"]. */
    /**
     * Updates one requirement on the page.
     * Inputs: data (object, the JSON from /progress).
     * Returns: nothing. Changes the count, or the Mark done button and "(overdue)" text.
     */
    function updateRequirement(data) {
        if (data.kind === "count") {
            let count = document.querySelector("#req-" + data.requirement_id + "-count");
            count.textContent = data.done_count + " / " + data.target_count;
        }
        else {
            let button = document.querySelector("#req-" + data.requirement_id + "-toggle");
            // Only deadlines whose date has passed have this text, so it may be null
            let overdue = document.querySelector("#req-" + data.requirement_id + "-overdue");

            if (data.is_done === 1) {
                button.className = "btn btn-sm btn-secondary js-progress";
                button.textContent = "Done";
                if (overdue) {
                    overdue.classList.add("d-none");
                }
            }
            else {
                button.className = "btn btn-sm btn-outline-secondary js-progress";
                button.textContent = "Mark done";
                if (overdue) {
                    overdue.classList.remove("d-none");
                }
            }
        }
    }

    /* The following function was generated with the help of Claude Code and then
       reviewed/modified by [names] to [describe what was changed, or "verify behavior"]. */
    /**
     * Updates the comp's progress bar and status badge.
     * Inputs: data (object, the JSON from /progress).
     * Returns: nothing. Changes the bar and the badge.
     */
    function updateComp(data) {
        let bar = document.querySelector("#comp-" + data.comp_id + "-bar");
        bar.style.width = data.percent + "%";
        bar.textContent = data.percent + "%";
        // The server picks the class, so the rules for colors are only in helpers.py
        bar.className = "progress-bar " + data.status_class;
        // Screen readers read this value from the element around the bar
        bar.parentElement.setAttribute("aria-valuenow", data.percent);

        let badge = document.querySelector("#comp-" + data.comp_id + "-status");
        badge.className = "badge " + data.status_class;
        badge.textContent = data.status;
    }

    /* The following function was generated with the help of Claude Code and then
       reviewed/modified by [names] to [describe what was changed, or "verify behavior"]. */
    /**
     * Sends one progress change to the server, then updates the page.
     * Inputs: button (the button that was clicked).
     * Returns: nothing useful. It is async so it can wait for the server's reply.
     */
    async function sendProgress(button) {
        // data-req-id in the HTML becomes dataset.reqId in JavaScript
        let reqId = button.dataset.reqId;
        let action = button.dataset.action;

        // Runs on each progress click. Sends the requirement's id and the action to /progress.
        // The JSON reply updates the count or button, the bar and the badge, or shows an error.
        let response = await fetch("/progress", {
            method: "POST",
            headers: {"Content-Type": "application/x-www-form-urlencoded"},
            body: "id=" + reqId + "&action=" + action
        });
        let data = await response.json();

        if (!data.ok) {
            showAlert(data.error);
        }
        else {
            // It worked, so hide any earlier error
            document.querySelector("#js-alert").classList.add("d-none");
            updateRequirement(data);
            updateComp(data);
        }
    }

    // When a +, - or Mark done button is clicked, send that change to the server
    let buttons = document.querySelectorAll(".js-progress");
    for (let i = 0; i < buttons.length; i++) {
        buttons[i].addEventListener("click", function() {
            sendProgress(buttons[i]);
        });
    }

    // When a delete form is submitted, ask first. Cancel stops the form from being sent.
    let forms = document.querySelectorAll(".js-confirm");
    for (let i = 0; i < forms.length; i++) {
        forms[i].addEventListener("submit", function(event) {
            if (!confirm(forms[i].dataset.confirm)) {
                event.preventDefault();
            }
        });
    }
});
