
import yaml
from pathlib import Path


from flask import Flask, render_template, request
from cluster_explorer.slurm import scontrol
from cluster_explorer.slurm.sinfo import get_partitions
from cluster_explorer.formatting.compile_regex import compile_regex

#app = Flask(__name__)
app = Flask("cluster-explorer")


@app.route("/")
def index():
    print("Starting index route")


    with open("cluster_explorer/config/system_customization.yaml", "r") as f:
        system_customization = yaml.safe_load(f)


    clusters = system_customization.get("clusters", {})

    selected_cluster = request.args.get(
        "cluster",
        system_customization.get("default_cluster", next(iter(clusters)))
    )


    if selected_cluster not in clusters:
        selected_cluster = system_customization.get("default_cluster", next(iter(clusters)))

    error_message = None
    conf_file = clusters[selected_cluster]["conf_file"]
    print(f"Selected cluster: {selected_cluster}")
    print(f"Configuration file: {conf_file}")

    if conf_file is not None:
        import os

        app.logger.warning("Configured conf_file: %r", conf_file)
        app.logger.warning("Running as UID: %s", os.getuid())
        app.logger.warning("Current working directory: %s", os.getcwd())
        app.logger.warning("Resolved path: %s", Path(conf_file).resolve())
        app.logger.warning("Path exists: %s", Path(conf_file).exists())
        app.logger.warning("Path is file: %s", Path(conf_file).is_file())
        app.logger.warning("Path readable: %s", os.access(conf_file, os.R_OK))
        if not Path(conf_file).is_file():
            print("CONFIG FILE DOES NOT EXIST")
            error_message = (
                f"Slurm configuration file not found: {conf_file}"
            )
            conf_file = None
            print("Returning error page")

            return render_template("index.html", cluster_data={},reason_dict={},partitions={},system_customization=system_customization, max_cpus=None,max_gpus=None,clusters=None,selected_cluster=selected_cluster,error_message=error_message)
            
    print("About to execute Slurm commands")

    system_customization["job_settings"]["gpu_format"] = compile_regex(system_customization["job_settings"]["gpu_format"])
    system_customization["node_types"]["gpu_nodes"]["sc_node_format"] = compile_regex(system_customization["node_types"]["gpu_nodes"]["sc_node_format"])

    cluster_data, reason_dict = scontrol.scontrol_show_nodes(system_customization,conf_file)
    cluster_data = scontrol.scontrol_show_jobs(cluster_data,system_customization,conf_file)
    max_cpus = max(node["effective_cpus"] for node in cluster_data.values())
    max_gpus = max((node["gpus_on_node"] or 0 for node in cluster_data.values()),default=0)
    partitions = get_partitions(conf_file)
    clusters = system_customization.get("clusters", {})
    return render_template("index.html", cluster_data=cluster_data,reason_dict=reason_dict,partitions=partitions,system_customization=system_customization, max_cpus=max_cpus,max_gpus=max_gpus,clusters=clusters,selected_cluster=selected_cluster,error_message=error_message)

if __name__ == "__main__":
    app.run(debug=True)
