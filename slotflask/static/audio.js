// 全域背景音樂控制器
const bgMusic = new Audio("/music/4442.mp3");
bgMusic.loop = true;

document.addEventListener("DOMContentLoaded", function() {
    // 動態插入音樂控制懸浮視窗
    const widget = document.createElement("div");
    widget.className = "music-widget";
    widget.innerHTML = `
        <button id="musicToggleBtn" class="music-toggle-btn">🎵 播放背景音樂</button>
        <div class="volume-container">
            <span class="volume-icon">🔊</span>
            <input type="range" id="musicVolumeSlider" class="music-volume-slider" min="0" max="1" step="0.05" value="0.3">
        </div>
    `;
    document.body.appendChild(widget);

    const toggleBtn = document.getElementById("musicToggleBtn");
    const volumeSlider = document.getElementById("musicVolumeSlider");

    // 載入先前的設定
    const isPlaying = localStorage.getItem("music_playing") === "true";
    const savedVolume = localStorage.getItem("music_volume") !== null ? parseFloat(localStorage.getItem("music_volume")) : 0.3;

    bgMusic.volume = savedVolume;
    volumeSlider.value = savedVolume;

    // 嘗試自動播放
    if (isPlaying) {
        const playPromise = bgMusic.play();
        if (playPromise !== undefined) {
            playPromise.then(() => {
                toggleBtn.textContent = "⏸️ 暫停背景音樂";
                toggleBtn.classList.add("playing");
            }).catch(error => {
                console.log("瀏覽器攔截自動播放，等待使用者互動。");
                localStorage.setItem("music_playing", "false");
            });
        }
    }

    // 點擊開關事件
    toggleBtn.addEventListener("click", function() {
        if (bgMusic.paused) {
            bgMusic.play().then(() => {
                toggleBtn.textContent = "⏸️ 暫停背景音樂";
                toggleBtn.classList.add("playing");
                localStorage.setItem("music_playing", "true");
            }).catch(err => {
                alert("播放失敗！請確認專案的 music/ 資料夾下是否有名為 4442.mp3 的音樂檔案。");
            });
        } else {
            bgMusic.pause();
            toggleBtn.textContent = "🎵 播放背景音樂";
            toggleBtn.classList.remove("playing");
            localStorage.setItem("music_playing", "false");
        }
    });

    // 音量滑桿事件
    volumeSlider.addEventListener("input", function() {
        bgMusic.volume = this.value;
        localStorage.setItem("music_volume", this.value);
    });
});
