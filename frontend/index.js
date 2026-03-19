document.addEventListener('DOMContentLoaded', () => {
    const chatContainer = document.getElementById('chat-container');
    const chatInput = document.getElementById('chat-input');
    const sendBtn = document.getElementById('send-btn');

    const API_URL = 'http://localhost:8000/chat';

    function addMessage(text, isUser = false) {
        const messageDiv = document.createElement('div');
        messageDiv.classList.add('message');
        messageDiv.classList.add(isUser ? 'user-message' : 'bot-message');

        const avatar = document.createElement('div');
        avatar.classList.add('avatar');
        avatar.textContent = isUser ? '👤' : '🤖';

        const content = document.createElement('div');
        content.classList.add('message-content');
        
        const p = document.createElement('p');
        p.textContent = text;
        content.appendChild(p);

        if (isUser) {
            messageDiv.appendChild(content);
            messageDiv.appendChild(avatar);
        } else {
            messageDiv.appendChild(avatar);
            messageDiv.appendChild(content);
        }

        chatContainer.appendChild(messageDiv);
        chatContainer.scrollTop = chatContainer.scrollHeight;
    }

    async function sendMessage() {
        const text = chatInput.value.trim();
        if (!text) return;

        addMessage(text, true);
        chatInput.value = '';

        try {
            const response = await fetch(API_URL, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify({ message: text })
            });

            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }

            const data = await response.json();
            addMessage(data.message);
        } catch (error) {
            console.error('Fetch error:', error);
            // Fallback simulation if backend is not running
            setTimeout(() => {
                let fallbackMsg = "Connecting to backend... (If you are running locally, make sure the python server is started on port 8000).";
                if (text.toLowerCase().includes('sales')) {
                    fallbackMsg = "Simulation: Graphing sales data... We saw a peak in March.";
                } else if (text.toLowerCase().includes('hello')) {
                    fallbackMsg = "Simulation: Hi there! How can I help you analyze data today?";
                }
                addMessage(fallbackMsg);
            }, 1000);
        }
    }

    sendBtn.addEventListener('click', sendMessage);

    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            sendMessage();
        }
    });
});
