# What was seen of the reference (no rea-video run)

`scripts/new-case.sh` failed: YouTube answered "Sign in to confirm you're not a bot" (HTTP 429 first). Per CLAUDE.md, no workaround was tried.
So there is no `review_answers.json` or `summary.txt` for this case. Everything below comes from public, text-safe sources:
the channel's video list (`yt-dlp --flat-playlist`, titles and view counts only) and YouTube's public thumbnails
(`i.ytimg.com/vi/<id>/hq720.jpg` and `hq1/hq2/hq3.jpg`, the automatic frames at ~25/50/75 % of the video). None of these images are committed.

## Channel (@itsmemx, "ItsMeMx")
- Long videos: "I Built … in Minecraft" (skyscrapers, Stranger Things), 8–15 min.
- Shorts: "<landmark> in Minecraft Timelapse! #minecraft #minecraftbuilding". The biggest one is Minas Tirith (≈6.9 M views), then the
  Statue of Liberty (≈879 k) and the Burj Khalifa (≈565 k). Fantasy-franchise builds (LOTR: Minas Tirith, Isengard, Eye of Sauron; GoT: Red Keep) sit next to real landmarks.

## Reference short: "Minas Tirith in Minecraft Timelapse!" (_Kwq7eGAQd0)
| | Seen |
|---|---|
| Picture | Real Minecraft footage with a realistic shader pack: soft shadows, haze, volumetric clouds, blue water. Not AI. |
| Structure | One build seen in stages. ~25 %: an empty grassy landscape with a few houses. ~50 %: the citadel's floor plan laid out as flat stone rings on cleared sand. ~75 %: the full white tiered city with its spur wall. End/thumbnail: the finished city from high above, clouds drifting around it. |
| Camera | Free-flying drone (spectator mode): high three-quarter top-down angles that suit 9:16, slow push or orbit, cuts between stages. |
| Overlays | The hook is a white quoted caption on the first shot: “We need a small castle to mark the spawn”, an ironic understatement before a giant build. A faint "ItsMeMx" watermark sits low in the frame (seen in the Isengard short). |
| Audio | Not heard (no download). These shorts usually run on a music bed; to be checked once the file is available. |
| Hook | The understatement joke plus the size contrast: empty field → plan → mega-build. Viewers stay for the reveal. |

To finish the breakdown: drop the MP4 into `refs/003-minecraft-timelapse-castle/ref.mp4` and run
`rea-video decompose refs/003-minecraft-timelapse-castle/ref.mp4 -o out/003-minecraft-timelapse-castle --lang en`, then review as usual.
