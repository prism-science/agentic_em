#!/usr/bin/env bash
# F5: Select 2D without a GUI (selected_templates), then interactive actions on a second job.
set -u
cs set-param J18 selected_templates=0,1,2
cs queue J18; cs wait J18 --timeout 900
cs job J18 | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['uid'],d['status'],{k:v['items'] for k,v in d['outputs'].items()})"
E=$(cs create select_2D --title "F5 select interactive" --input particles=J17.particles --input templates=J17.class_averages); echo "interactive select: $E"
cs queue $E
for i in $(seq 1 30); do st=$(cs job $E | python3 -c "import json,sys;print(json.load(sys.stdin)['status'])"); [ "$st" = waiting ] && break; sleep 10; done; echo "status: $st"
cs interact $E get_class_info | python3 -c "import json,sys;d=json.load(sys.stdin);print(len(d),'classes;', [(c['class_idx'],c['num_particles_total'],round(c['res_A'],1)) for c in d][:10])"
cs interact $E set_class_selected '{"class_idx": 0, "selected": true}' >/dev/null
cs interact $E set_class_selected '{"class_idx": 4, "selected": true}' >/dev/null
cs interact $E finish
cs wait $E --timeout 900
cs job $E | python3 -c "import json,sys;d=json.load(sys.stdin);print(d['uid'],d['status'],{k:v['items'] for k,v in d['outputs'].items()})"
