const approvalsBody = document.getElementById("approvalsBody");
const approvalsTable = document.getElementById("approvalsTable");
const loadingBox = document.getElementById("loadingBox");
const emptyBox = document.getElementById("emptyBox");
const refreshButton = document.getElementById("refreshButton");

const totalCount = document.getElementById("totalCount");
const pendingCount = document.getElementById("pendingCount");
const approvedCount = document.getElementById("approvedCount");
const rejectedCount = document.getElementById("rejectedCount");

async function fetchApprovals() {
    loadingBox.classList.remove("hidden");
    emptyBox.classList.add("hidden");
    approvalsTable.classList.add("hidden");

    try {
        const response = await fetch("/api/support/approvals");

        if (!response.ok) {
            throw new Error(`Failed to fetch approvals: ${response.status}`);
        }

        const data = await response.json();
        const items = data.items || [];

        renderStats(items);
        renderApprovals(items);

    } catch (error) {
        emptyBox.classList.remove("hidden");
        emptyBox.textContent = error.message;
    } finally {
        loadingBox.classList.add("hidden");
    }
}

function renderStats(items) {
    const pending = items.filter(item => item.status === "pending").length;
    const approved = items.filter(item => item.status === "approved").length;
    const rejected = items.filter(item => item.status === "rejected").length;

    totalCount.textContent = items.length;
    pendingCount.textContent = pending;
    approvedCount.textContent = approved;
    rejectedCount.textContent = rejected;
}

function renderApprovals(items) {
    approvalsBody.innerHTML = "";

    if (items.length === 0) {
        emptyBox.classList.remove("hidden");
        approvalsTable.classList.add("hidden");
        return;
    }

    approvalsTable.classList.remove("hidden");

    items.forEach((item) => {
        const row = document.createElement("tr");

        row.innerHTML = `
            <td>${item.id}</td>
            <td>${escapeHtml(item.user_id || "-")}</td>
            <td>${escapeHtml(item.order_id || "-")}</td>
            <td>${escapeHtml(item.action_type || "-")}</td>
            <td>${escapeHtml(item.reason || "-")}</td>
            <td>
                <span class="status ${item.status}">
                    ${item.status}
                </span>
            </td>
            <td>${escapeHtml(item.reviewed_by || "-")}</td>
            <td>
                ${renderActionButtons(item)}
            </td>
        `;

        approvalsBody.appendChild(row);
    });
}

function renderActionButtons(item) {
    if (item.status !== "pending") {
        return `<button class="disabled-btn" disabled>Reviewed</button>`;
    }

    return `
        <div class="action-buttons">
            <button class="approve-btn" onclick="approveRequest(${item.id})">
                Approve
            </button>

            <button class="reject-btn" onclick="rejectRequest(${item.id})">
                Reject
            </button>
        </div>
    `;
}

async function approveRequest(id) {
    const note = prompt("Write approval note:", "Approved after manual review.");

    if (note === null) {
        return;
    }

    await reviewRequest(id, "approve", note);
}

async function rejectRequest(id) {
    const note = prompt("Write rejection note:", "Rejected after manual review.");

    if (note === null) {
        return;
    }

    await reviewRequest(id, "reject", note);
}

async function reviewRequest(id, action, note) {
    try {
        const response = await fetch(`/api/support/approvals/${id}/${action}`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
            },
            body: JSON.stringify({
                reviewed_by: "admin_1",
                review_note: note,
            }),
        });

        if (!response.ok) {
            throw new Error(`Review failed: ${response.status}`);
        }

        await fetchApprovals();

    } catch (error) {
        alert(error.message);
    }
}

function escapeHtml(value) {
    return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#039;");
}

refreshButton.addEventListener("click", fetchApprovals);

fetchApprovals();