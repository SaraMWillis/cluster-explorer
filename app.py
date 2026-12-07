
import yaml

from flask import Flask, render_template
from cluster_explorer.slurm import scontrol
from cluster_explorer.slurm.sinfo import get_partitions
from cluster_explorer.formatting.compile_regex import compile_regex

#app = Flask(__name__)
app = Flask("cluster-explorer")


@app.route("/")
def index():


    with open("cluster_explorer/config/system_customization.yaml", "r") as f:
        system_customization = yaml.safe_load(f)

    system_customization["job_settings"]["gpu_format"] = compile_regex(system_customization["job_settings"]["gpu_format"])
    system_customization["node_types"]["gpu_nodes"]["sc_node_format"] = compile_regex(system_customization["node_types"]["gpu_nodes"]["sc_node_format"])

    cluster_data, reason_dict = scontrol.scontrol_show_nodes(system_customization)
    cluster_data = scontrol.scontrol_show_jobs(cluster_data,system_customization)
    max_cpus = max(node["effective_cpus"] for node in cluster_data.values())
    max_gpus = max((node["gpus_on_node"] or 0 for node in cluster_data.values()),default=0)
    partitions = get_partitions()
    return render_template("index.html", cluster_data=cluster_data,reason_dict=reason_dict,partitions=partitions,system_customization=system_customization, max_cpus=max_cpus,max_gpus=max_gpus)

if __name__ == "__main__":
    app.run(debug=True)
