// sse.js
const adminToken = sessionStorage.getItem('admin_token');
if(adminToken) {
    const es = new EventSource('/stream?token=' + encodeURIComponent(adminToken));
    es.onmessage = (e) => {
        try {
            const data = JSON.parse(e.data);
            const badge = document.getElementById('live-users-badge');
            if(badge) badge.textContent = `🟢 Jonli • ${data.active_now} faol`;
            
            const trA = document.getElementById('trend-active');
            if(trA) trA.textContent = data.active_now;
            
            const trU = document.getElementById('trend-users');
            if(trU) trU.textContent = data.users_today;
            
            const trD = document.getElementById('trend-downloads');
            if(trD) trD.textContent = data.downloads_today;
            
            const trAi = document.getElementById('trend-ai');
            if(trAi) trAi.textContent = data.ai_today;
        } catch(err) {}
    };
    es.onerror = () => {
        const badge = document.getElementById('live-users-badge');
        if(badge) badge.textContent = `🔴 Aloqa yo'q`;
    }
}
