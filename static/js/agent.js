const chatForm = document.getElementById("chatForm");
const messageInput = document.getElementById("messageInput");
const chatMessages = document.getElementById("chatMessages");
const sendButton = document.getElementById("sendButton");

const debugPanel = document.getElementById("debugPanel");
const debugOutput = document.getElementById("debugOutput");

const sampleButtons = document.querySelectorAll(".sample-btn");

const USER_ID = "user_123";

function addMessage(role, text) {
    const messageDiv = document.createElement("div");
    messageDiv.className = `message ${role === "user" ? "user-message" : "bot-message"}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "YOU" : "AI";

    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;

    messageDiv.appendChild(avatar);
    messageDiv.appendChild(bubble);

    chatMessages.appendChild(messageDiv);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}

function showDebugInfo(data) {
    debugPanel.classList.remove("hidden");

    const debugData = {
        intent: data.intent,
        confidence: data.confidence,
        selected_tool: data.selected_tool,
        tool_arguments: data.tool_arguments,
        action_taken: data.action_taken,
        requires_human_approval: data.requires_human_approval,
        tool_error: data.tool_error,
        approval_request_id: data.approval_request_id,
        approval_status: data.approval_status,
        classification: data.classification,
        data: data.data
    };

    debugOutput.textContent = JSON.stringify(debugData, null, 2);
}

async function sendMessage(message) {
    addMessage("user", message);

    sendButton.disabled = true;
    sendButton.textContent = "Sending...";

    try {
        const response = await fetch("/api/support/chat", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                user_id: USER_ID,
                message: message,
                order_id: null
            })
        });

        if (!response.ok) {
            throw new Error(`Request failed with status ${response.status}`);
        }

        const data = await response.json();

        addMessage("bot", data.reply);
        showDebugInfo(data);

    } catch (error) {
        addMessage(
            "bot",
            "Sorry, something went wrong while contacting the support agent."
        );

        debugPanel.classList.remove("hidden");
        debugOutput.textContent = JSON.stringify(
            {
                error: error.message
            },
            null,
            2
        );

    } finally {
        sendButton.disabled = false;
        sendButton.textContent = "Send";
    }
}

chatForm.addEventListener("submit", function (event) {
    event.preventDefault();

    const message = messageInput.value.trim();

    if (!message) {
        return;
    }

    messageInput.value = "";
    sendMessage(message);
});

sampleButtons.forEach((button) => {
    button.addEventListener("click", function () {
        const message = button.getAttribute("data-message");
        messageInput.value = message;
        messageInput.focus();
    });
});