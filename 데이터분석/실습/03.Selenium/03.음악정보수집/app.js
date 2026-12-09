let allSongs = [];
let displayedSongs = [];
let lyricsFontSize = 18;

const $ = (id) => document.getElementById(id);

async function loadData() {
  try {
    const artist = $("artistInput").value.trim();
    const filename = artist ? `${encodeURIComponent(artist)}.json` : "artist_songs.json";
    const response = await fetch(`./data/${filename}`);
    if (!response.ok) throw new Error("JSON 파일을 찾을 수 없습니다.");
    const data = await response.json();

    allSongs = data.songs || [];
    $("artistName").textContent = data.artist_query || "-";
    $("songCount").textContent = allSongs.length;
    $("lyricCount").textContent = allSongs.filter(song => song.lyric_available).length;
    $("collectedAt").textContent = `수집일: ${data.collected_at || "정보 없음"}`;
    renderSongs(allSongs);
  } catch (error) {
    $("songGrid").innerHTML = `<div class="empty">${error.message}<br>먼저 main.py를 실행해 JSON을 생성하세요.</div>`;
  }
}

function renderSongs(songs) {
  displayedSongs = songs;
  if (!songs.length) {
    $("songGrid").innerHTML = '<div class="empty">표시할 곡이 없습니다.</div>';
    return;
  }

  $("songGrid").innerHTML = songs.map((song, index) => `
    <article class="song-card">
      <h3>${index + 1}. ${escapeHtml(song.title || "곡명 정보 없음")}</h3>
      <p>아티스트 · ${escapeHtml(song.artist || "-")}</p>
      <p>앨범 · ${escapeHtml(song.album || "-")}</p>
      <p>발매일 · ${escapeHtml(song.release_date || "-")}</p>
      <p>장르 · ${escapeHtml(song.genre || "-")}</p>
      <span class="tag">${song.lyric_available ? "가사 영역 확인됨" : "가사 정보 없음"}</span>
      <button type="button" class="lyrics-button" data-song-index="${index}">가사 보기</button>
      <br><a href="${song.song_url}" target="_blank" rel="noopener">멜론 곡 페이지 열기 ↗</a>
    </article>
  `).join("");
}

function escapeHtml(value) {
  return String(value).replace(/[&<>"']/g, char => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#039;"
  })[char]);
}

function updateLyricsSize() {
  $("lyricsText").style.fontSize = `${lyricsFontSize}px`;
  $("lyricsSize").textContent = `${lyricsFontSize}px`;
  $("decreaseLyrics").disabled = lyricsFontSize <= 12;
  $("increaseLyrics").disabled = lyricsFontSize >= 36;
}

$("songGrid").addEventListener("click", (event) => {
  const button = event.target.closest(".lyrics-button");
  if (!button) return;
  const song = displayedSongs[Number(button.dataset.songIndex)];
  if (!song) return;

  $("lyricsTitle").textContent = song.title || "곡명 정보 없음";
  $("lyricsText").textContent = typeof song.lyrics === "string" && song.lyrics.trim()
    ? song.lyrics : "가사 정보가 없습니다.";
  updateLyricsSize();
  $("lyricsDialog").showModal();
});
$("closeLyrics").addEventListener("click", () => $("lyricsDialog").close());
$("lyricsDialog").addEventListener("keydown", (event) => {
  if (event.key === "Escape") {
    event.preventDefault();
    $("lyricsDialog").close();
  }
});
$("decreaseLyrics").addEventListener("click", () => {
  lyricsFontSize = Math.max(12, lyricsFontSize - 2);
  updateLyricsSize();
});
$("increaseLyrics").addEventListener("click", () => {
  lyricsFontSize = Math.min(36, lyricsFontSize + 2);
  updateLyricsSize();
});

$("loadButton").addEventListener("click", loadData);
$("filterInput").addEventListener("input", (event) => {
  const keyword = event.target.value.toLowerCase();
  const filtered = allSongs.filter(song =>
    [song.title, song.album, song.artist].join(" ").toLowerCase().includes(keyword)
  );
  renderSongs(filtered);
});

loadData();
