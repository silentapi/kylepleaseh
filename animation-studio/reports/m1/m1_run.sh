set -u
cd /home/user/kylepleaseh/animation-studio
source scripts/env.sh
M=.cache/fixtures/m1
mv $M/frames $M/frames_old_$(date +%s) 2>/dev/null   # keep earlier partial runs (no deletion)
studio render-job $M/job.json > $M/run_a.json 2>&1 &
until [ -f $M/frames/frame_manifest.json ] && [ "$(python3 -c "import json;print(len(json.load(open('$M/frames/frame_manifest.json'))['frames']))" 2>/dev/null || echo 0)" -ge 40 ]; do sleep 3; done
pkill -9 -f 'studio render-job'; pkill -9 -f 'render_job.py'; sleep 2
echo "KILLED manifest_frames=$(python3 -c "import json;print(len(json.load(open('$M/frames/frame_manifest.json'))['frames']))") pngs=$(ls $M/frames | grep -c '^frame_.*png$')"
studio render-job $M/job.json --plan > $M/plan_after_kill.json
echo "PLAN_TODO=$(python3 -c "import json;print(len(json.load(open('$M/plan_after_kill.json'))['plan']['todo']))")"
studio render-job $M/job.json > $M/run_b.json 2>&1; echo "RESUME_RC=$?"
python3 -c "import json;d=json.load(open('$M/run_b.json'));r=d['result'];print('RESUME rendered',len(r['rendered']),'skipped',len(r['skipped_valid']),'failed',r['failed'])"
studio encode $M/frames $M/m1_slice.mp4 --frames 150 > $M/encode.json 2>&1; echo "ENCODE_RC=$?"
echo M1_DONE
