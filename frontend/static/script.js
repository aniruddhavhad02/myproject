// const backendUrl = "http://localhost:8000";
// fetch("http://127.0.0.1:8000/api/auth/register", {
//     method: "POST",
//     body: formData
// })
// fetch("http://127.0.0.1:8000/api/auth/login", {
//     method: "POST",
//     headers: { "Content-Type": "application/json" },
//     body: JSON.stringify({ username, password })
// });

// fetch("http://127.0.0.1:8000/api/memories/upload", {
//     method: "POST",
//     body: formData   // if you’re uploading files
// });

// async function uploadVoice() {
//     const fileInput = document.getElementById("voice-upload");
//     const resultDiv = document.getElementById("voice-upload-result");
//     if (!fileInput.files.length) return;
//     const formData = new FormData();
//     formData.append("file", fileInput.files[0]);
//     const res = await fetch(`${backendUrl}/upload-voice/`, {
//         method: "POST",
//         body: formData
//     });
//     const data = await res.json();
//     resultDiv.innerText = data.message || "Error uploading voice file.";
// }

// async function imageToText() {
//     const fileInput = document.getElementById("image-upload");
//     const resultDiv = document.getElementById("image-text-result");
//     if (!fileInput.files.length) return;
//     const formData = new FormData();
//     formData.append("file", fileInput.files[0]);
//     const res = await fetch(`${backendUrl}/image-to-text/`, {
//         method: "POST",
//         body: formData
//     });
//     const data = await res.json();
//     resultDiv.innerText = data.text || "Error converting image.";
// }

// async function voiceToText() {
//     const fileInput = document.getElementById("voice-to-text-upload");
//     const resultDiv = document.getElementById("voice-to-text-result");
//     if (!fileInput.files.length) return;
//     const formData = new FormData();
//     formData.append("file", fileInput.files[0]);
//     const res = await fetch(`${backendUrl}/voice-to-text/`, {
//         method: "POST",
//         body: formData
//     });
//     const data = await res.json();
//     resultDiv.innerText = data.text || "Error converting voice.";
// }

// ✅ Correct backend URL (FastAPI server)
const backendUrl = "http://127.0.0.1:8000";

// ----------------- AUTH -----------------

// Signup
async function signup(username, password) {
    const res = await fetch(`${backendUrl}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });
    return await res.json();
}

// Login
async function login(username, password) {
    const res = await fetch(`${backendUrl}/api/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
    });
    return await res.json();
}

// ----------------- MEMORIES -----------------

// Upload memory (photo, text, etc.)
async function uploadMemory(formData) {
    const res = await fetch(`${backendUrl}/api/memories/upload`, {
        method: "POST",
        body: formData
    });
    return await res.json();
}

// ----------------- AI FEATURES -----------------

// Upload Voice File
async function uploadVoice() {
    const fileInput = document.getElementById("voice-upload");
    const resultDiv = document.getElementById("voice-upload-result");
    if (!fileInput.files.length) return;

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    const res = await fetch(`${backendUrl}/upload-voice/`, {
        method: "POST",
        body: formData
    });

    const data = await res.json();
    resultDiv.innerText = data.message || "Error uploading voice file.";
}

// Image → Text
async function imageToText() {
    const fileInput = document.getElementById("image-upload");
    const resultDiv = document.getElementById("image-text-result");
    if (!fileInput.files.length) return;

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    const res = await fetch(`${backendUrl}/image-to-text/`, {
        method: "POST",
        body: formData
    });

    const data = await res.json();
    resultDiv.innerText = data.text || "Error converting image.";
}

// Voice → Text
async function voiceToText() {
    const fileInput = document.getElementById("voice-to-text-upload");
    const resultDiv = document.getElementById("voice-to-text-result");
    if (!fileInput.files.length) return;

    const formData = new FormData();
    formData.append("file", fileInput.files[0]);

    const res = await fetch(`${backendUrl}/voice-to-text/`, {
        method: "POST",
        body: formData
    });

    const data = await res.json();
    resultDiv.innerText = data.text || "Error converting voice.";
}
