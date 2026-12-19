import os
import sys
import time
import json
import asyncio
import requests
import google.generativeai as genai
import edge_tts
import ffmpeg

# 1. Gemini AI: Topic Picker & Script Generator
def generate_ai_content():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise ValueError("GEMINI_API_KEY environment variable missing!")
    
    genai.configure(api_key=api_key)
    model = genai.GenerativeModel("gemini-1.5-flash")

    prompt = """
    Act as a viral YouTube Shorts strategist for US/UK/CA audience.
    Pick 1 trending horror, thriller, or suspense gaming topic (like horror game lore, Easter eggs, or scary moments).
    Write a 40-second script with a punchy 2-second hook.
    Output MUST be strict JSON:
    {
      "title": "SEO title with strong hook",
      "script": "Voiceover script in natural English",
      "hook_text": "First 2 seconds text overlay",
      "tags": ["tag1", "tag2", "tag3"],
      "pexels_query": "specific search term for HD clips"
    }
    """
    
    response = model.generate_content(prompt)
    try:
        # Clean markdown code blocks if any
        raw_text = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(raw_text)
        return data
    except Exception as e:
        print(f"Error parsing Gemini response: {e}")
        sys.exit(1)

# 2. Edge-TTS: Text to US English Audio
async def generate_voiceover(text, output_audio_path="voice.mp3"):
    print("Generating US English voiceover...")
    communicate = edge_tts.Communicate(text, "en-US-GuyNeural")
    await communicate.save(output_audio_path)
    print("Voiceover saved successfully.")

# 3. Pexels API: Download HD Stock Video
def download_pexels_video(query, output_video_path="input_video.mp4"):
    print(f"Searching Pexels for: {query}")
    api_key = os.getenv("PEXELS_API_KEY")
    if not api_key:
        raise ValueError("PEXELS_API_KEY environment variable missing!")

    headers = {"Authorization": api_key}
    url = f"https://api.pexels.com/v1/search?query={query}&per_page=3&orientation=portrait"
    
    resp = requests.get(url, headers=headers).json()
    videos = resp.get("videos", [])
    
    if not videos:
        raise Exception("No videos found on Pexels!")

    # Pick highest quality video link
    video_url = videos[0]["video_files"][0]["link"]
    for vf in videos[0]["video_files"]:
        if vf.get("width", 0) >= 720 and vf.get("file_type") == "video/mp4":
            video_url = vf["link"]
            break

    print(f"Downloading video from {video_url}...")
    v_resp = requests.get(video_url, stream=True)
    with open(output_video_path, "wb") as f:
        for chunk in v_resp.iter_content(chunk_size=8192):
            f.write(chunk)
    print("Video downloaded successfully.")

# 4. FFmpeg: Edit, Overlay Captions & Render 9:16 Short
def render_short(input_video, audio_path, hook_text, output_video="final_short.mp4"):
    print("Rendering final short with FFmpeg...")
    try:
        # Basic FFmpeg filter to trim video to audio duration, overlay hook text, and set 9:16
        input_stream = ffmpeg.input(input_video)
        audio_stream = ffmpeg.input(audio_path).audio

        video_stream = input_stream.video.filter("crop", "min(iw, ih*9/16)", "ih").filter("scale", 1080, 1920)
        
        # Add text overlay for hook
        video_stream = video_stream.drawtext(
            text=hook_text,
            x="(w-text_w)/2",
            y=150,
            fontsize=72,
            fontcolor="white",
            shadowcolor="black",
            shadowx=4,
            shadowy=4
        )

        out = ffmpeg.output(video_stream, audio_stream, output_video, vcodec="libx264", acodec="aac", shortest=None)
        out.run(overwrite_output=True)
        print(f"Render complete: {output_video}")
    except ffmpeg.Error as e:
        print("FFmpeg error:", e.stderr.decode() if e.stderr else str(e))
        sys.exit(1)

# Main Execution Flow
def main():
    print("Starting zero-touch script generation...")
    content = generate_ai_content()
    
    # Save metadata for uploader
    with open("meta.json", "w") as f:
        json.dump(content, f, indent=4)

    # Run Async Voiceover
    asyncio.run(generate_voiceover(content["script"]))

    # Download Video
    download_pexels_video(content["pexels_query"])

    # Render Final MP4
    render_short("input_video.mp4", "voice.mp3", content["hook_text"])

if __name__ == "__main__":
    main()
