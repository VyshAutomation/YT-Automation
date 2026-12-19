# 1. Gemini AI: Topic Picker & Script Generator
def generate_ai_content():
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable missing!")

    youtube_api_key = os.getenv('YOUTUBE_API_KEY')
    if not youtube_api_key:
        raise ValueError("YOUTUBE_API_KEY environment variable missing!")

    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = """
    Act as a viral YouTube Shorts strategist for US/UK/CA audience.
    Pick 1 trending horror, thriller, or suspense gaming topic (like horror game lore, etc.).
    Write a 40-second script with a punchy 2-second hook.
    Output MUST be strict JSON:
    {
      "title": "SEO title with strong hook",
      "script": "Voiceover script in natural English",
      "hook_text": "First 2 seconds text overlay",
      "tags": ["tag1", "tag2", "tag3"],
      "pexels_query": "Specific search term for HD clips"
    }
    """
    response = model.generate_content(prompt)
    try:
        raw_text = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw_text)
        return data
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        sys.exit(1)

# 2. Edge-TTS: Text to US English Audio
async def generate_voiceover(text, output_audio_path="voice.mp3"):
    print("Generating US English voiceover...")
    comm = edge_tts.Communicate(text, "en-US-GuyNeural")
    await comm.save(output_audio_path)
    print("Voiceover saved successfully.")

# 3. Pexels API: Download HD Stock Video
def download_pexels_video(query, output_video_path="input_video.mp4"):
    api_key = os.getenv('PEXELS_API_KEY')
    if not api_key:
        raise ValueError("PEXELS_API_KEY environment variable missing!")

    url = f"https://api.pexels.com/videos/v1/search?query={query}&page=1&per_page=1&orientation=portrait"
    resp = requests.get(url, headers={"Authorization": api_key})
    if resp.status_code != 200:
        raise Exception(f"Pexels API failed with status {resp.status_code}")
    data = resp.json()
    if not data.get("videos"):
        raise Exception("No videos found on Pexels!")

    # Pick highest quality video link
    video_url = data["videos"][0]["video_files"][0]["link"]
    for vf in data["videos"][0]["video_files"]:
        if vf.get("width", 0) >= 720 and vf.get("file_type") == "video/mp4":
        video_url = vf["link"]
        break

    print(f"Downloading video from {video_url}...")
    v_resp = requests.get(video_url, stream=True)
    with open(output_video_path, "wb") as f:
        for chunk in v_resp.iter_content(chunk_size=8192):
            f.write(chunk
    print("Video downloaded successfully.")

# 4. FFmpeg: Edit, Overlay Captions & Render 9:16 Short
def render_short(input_video, audio_path, hook_text, output_video="final_short.mp4"):
    try:
        # Basic FFmpeg filter to trim video to audio duration, overlay hook text, and set to 9:16
        input_stream = ffmpeg.input(input_video)

        audio_stream = ffmpeg.input(audio_path)

        video_stream = input_stream.video.filter("crop", "min(iw, ih*9/16)", "ih").filter("scale", 720, 1280)

        # Add text overlay for hook
        video_stream = video_stream.drawtext(
            text=hook_text,
            x="(w-text_w)/2",
            y=150,
