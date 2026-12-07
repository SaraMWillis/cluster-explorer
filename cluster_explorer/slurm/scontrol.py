#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import subprocess, json, sys, re, os
from cluster_explorer.formatting.compile_regex import compile_regex



'''
For debugging:

node_types:
    default: 
        name: "Standard Nodes"
    gpu_nodes:
        name: "GPU Nodes"
        sc_node_field: "gres"
        sc_node_format:
            - "gpu:volta:?(*)" 
            - "gpu:nvidia_a100_80gb_pcie_2g.20gb:?(*)"
        sc_job_field: "gres_used"
        sc_job_format:
            - "gpu:volta:?(*)" 
            - "gpu:nvidia_a100_80gb_pcie_2g.20gb:?(*)"
    high_memory:
        name: High Memory Nodes
        sc_node_field: "features"
        sc_node_field_type: "set"
        sc_node_format: "hi_mem"
        sc_node_comparison: "in"
        
'''

def gpu_count(patterns,string):
    if not string:
        return None
    for regex_pattern in patterns:
        match = re.fullmatch(regex_pattern, string)
        if match:
            captures = list(match.groups())
            if captures[0] == None:
                return 1
            else:
                return captures[0] 
    return None                


def classify_node(system_customization,node_data):
    for node_type, node_type_specs in system_customization["node_types"].items():
        if node_type != "default": 
            if node_type != "gpu_nodes":
                sc_key = node_type_specs["sc_node_field"]
                sc_format = node_type_specs["sc_node_format"]
                sc_field_type = node_type_specs["sc_node_field_type"]
                sc_comparison = node_type_specs["sc_node_comparison"]
                if sc_field_type == "set":
                    actual_val = set(node_data[sc_key])
                    if sc_comparison == "equals":
                        if set(sc_format) == actual_val:
                            return node_type, None, None
                    elif sc_comparison == "subset":
                        if set(sc_format).issubset(actual_val):
                            return node_type, None, None
                    elif sc_comparison == "in":
                        if sc_format in actual_val:
                            return node_type, None, None
            else:
                sc_key = node_type_specs["sc_node_field"]
                sc_usage_key = node_type_specs["sc_node_usage_field"]
                sc_format = node_type_specs["sc_node_format"]
                actual_val = node_data[sc_key]
                alloc_val = node_data[sc_usage_key]
                if actual_val != "":
                    num_gpus = gpu_count(sc_format,actual_val)
                    alloc_gpus = gpu_count(sc_format, alloc_val)
                    if num_gpus != None:
                        return node_type, num_gpus, alloc_gpus
    return "default", None, None

'''
EXPANSION NEEDED
Right now, I'm only covering my exact needs. I'd like to expand this 
to include different types of comparisons. Since node classification
does the same thing, this might need its own submodule.
Sounds like some fun code refactoring lies in my future...
'''
def annotate_node(system_customization,node_data):
    for a, v in system_customization["node_annotations"].items():
        actual_val = node_data[v["sc_field"]]
        if v["sc_field_type"] == "set":
            actual_val = set(actual_val)
            if v["sc_comparison"] == "equals":
                if set(v["sc_format"]) == actual_val:
                    return v["annotation"],v["name"]
            if v["sc_comparison"] == "in":
                if set(v["sc_format"]).issubset(actual_val):
                    return v["annotation"], v["name"]
    return "", ""




def scontrol_show_nodes(system_customization,conf_file):
    node_dict = dict({})
    reason_dict = {}
    if conf_file != None:
        p = subprocess.Popen([f'SLURM_CONF={conf_file} scontrol show nodes --all -d --json'],stdout=subprocess.PIPE,shell=True)
    else:
        p = subprocess.Popen(['scontrol show nodes --all -d --json'],stdout=subprocess.PIPE,shell=True)
    out,err = p.communicate()
    if err != None and err.decode("utf-8",'ignore') != "":
        print("Oops, something has gone wrong!")
        print(err)
        sys.exit(1)
    output = json.loads(out.decode('utf-8','ignore'))
    node_info = output["nodes"]
    down_int = 1
    for node in node_info:
        node_type, gpu_count, gpu_alloc = classify_node(system_customization,node)
        annotation, annotate_name = annotate_node(system_customization,node)
        modal_display_annotation = f"{annotation} {annotate_name}"
        if gpu_count != None:
            gpu_count = int(gpu_count)
        if gpu_alloc != None:
            gpu_alloc = int(gpu_alloc)

        state = node["state"]
        reason = node["reason"]

        hostname = node["hostname"]
        utilization = float(node["alloc_cpus"]) / float(node["effective_cpus"])*100
        if gpu_count != None:
            gpu_utilization =  float(gpu_alloc) / float(gpu_count) * 100
        else:
            gpu_utilization = None

        if "DOWN" in state or "DRAIN" in state or "NOT_RESPONDING" in state:
            if "DRAIN" in state:
                display_state = "DRAIN"
            elif "DOWN" in state:
                display_state = "DOWN"
    

            if reason not in reason_dict.keys():
                reason_dict[reason] = str(down_int)
                #display_state += f" [{down_int}]"
                node_dict[hostname] = {"gres":node["gres"],"gres_used":node["gres_used"],"effective_cpus":node["effective_cpus"],"alloc_cpus":node["alloc_cpus"],"state":display_state,"reason":node["reason"],"features":node["features"],"type": node_type,"utilization": utilization,"allowed_partitions":  node["partitions"],"USERS": {},"PARTITIONS": {}, "JOBS": {}, "node_code" : str(down_int), "name": node["name"], "gpus_on_node": gpu_count, "gpus_allocated": gpu_alloc, "gpu_utilization": gpu_utilization, "annotation" : annotation,"modal_display_annotation":modal_display_annotation}
                down_int +=1 
            else:
                #display_state += f" [{reason_dict[reason]}]"
                node_dict[hostname] = {"gres":node["gres"],"gres_used":node["gres_used"],"effective_cpus":node["effective_cpus"],"alloc_cpus":node["alloc_cpus"],"state":display_state,"reason":node["reason"],"features":node["features"],"type": node_type,"utilization": utilization,"allowed_partitions":  node["partitions"],"USERS": {},"PARTITIONS": {}, "JOBS": {}, "node_code" : reason_dict[reason], "name": node["name"], "gpus_on_node": gpu_count, "gpus_allocated": gpu_alloc, "gpu_utilization": gpu_utilization, "annotation" : annotation,"modal_display_annotation":modal_display_annotation}
        else:
            node_dict[hostname] = {"gres":node["gres"],"gres_used":node["gres_used"],"effective_cpus":node["effective_cpus"],"alloc_cpus":node["alloc_cpus"],"state":"","reason":node["reason"],"features":node["features"],"type": node_type,"utilization": utilization,"allowed_partitions":  node["partitions"],"USERS": {},"PARTITIONS": {}, "JOBS": {}, "node_code" : None,"name": node["name"], "gpus_on_node": gpu_count, "gpus_allocated": gpu_alloc, "gpu_utilization": gpu_utilization, "annotation" : annotation, "modal_display_annotation":modal_display_annotation}
    
        

    return node_dict, reason_dict

def scontrol_show_jobs(node_dict,system_customization,conf_file):
    env = os.environ.copy()
    env["SLURM_CONF"] = conf_file
    if conf_file != None:
        p = subprocess.Popen([f'SLURM_CONF={conf_file} scontrol show jobs --all -d --json'],stdout=subprocess.PIPE,shell=True)
    else:
        p = subprocess.Popen(['scontrol show jobs --all -d --json'],stdout=subprocess.PIPE,shell=True)
    out,err = p.communicate()
    if err != None and err.decode("utf-8",'ignore') != "":
        print("Oops, something has gone wrong!")
        print(err)
        sys.exit(1)
    output = json.loads(out.decode('utf-8','ignore'))
    for i in output["jobs"]:
        if "RUNNING" in i["job_state"]:
            user = i["user_name"]
            job_id = i["job_id"]
            partition = i["partition"]
            tres_per_node = i["tres_per_node"]
            cpu_dist = i["job_resources"]["nodes"]["allocation"]
            gpu_field = system_customization["job_settings"]["gpu_field"]
            gpu_format = system_customization["job_settings"]["gpu_format"]

            # For job dict
            restarts = i["restart_cnt"]
            end_time = i["end_time"]["number"]


            for node in cpu_dist:

                node_name = node["name"]
                cpu_count = int(node["cpus"]["count"])
                reserved_gpus = gpu_count(gpu_format,i[gpu_field])
                if reserved_gpus == None:
                    reserved_gpus = 0
                #gpu_count = 0
                if user not in node_dict[node_name]["USERS"].keys():
                    node_dict[node_name]["USERS"][user] = {partition : {"cpu": cpu_count, "gpu": int(reserved_gpus)}, "total": {"cpu": cpu_count, "gpu": int(reserved_gpus)}}

                else:
                    if partition not in node_dict[node_name]["USERS"][user].keys():
                        node_dict[node_name]["USERS"][user][partition] = {"cpu": cpu_count, "gpu": int(reserved_gpus)}
                        node_dict[node_name]["USERS"][user]["total"]["cpu"] += cpu_count
                        node_dict[node_name]["USERS"][user]["total"]["gpu"] += int(reserved_gpus)
                    else:
                        node_dict[node_name]["USERS"][user][partition]["cpu"] += cpu_count
                        node_dict[node_name]["USERS"][user][partition]["gpu"] += int(reserved_gpus)
                        node_dict[node_name]["USERS"][user]["total"]["cpu"] += cpu_count
                        node_dict[node_name]["USERS"][user]["total"]["gpu"] += int(reserved_gpus)

                if partition not in node_dict[node_name]["PARTITIONS"].keys():
                    node_dict[node_name]["PARTITIONS"][partition] = {"cpu" :cpu_count, "gpu": int(reserved_gpus)}
                else:
                    node_dict[node_name]["PARTITIONS"][partition]["cpu"] += cpu_count
                    node_dict[node_name]["PARTITIONS"][partition]["gpu"] += int(reserved_gpus)
                node_dict[node_name]["JOBS"][job_id] = {"user" : user,
                                                       "end_time": end_time,
                                                       "restarts": restarts,
                                                       "partition": partition,
                                                       "cpu_count": cpu_count,
                                                       "gpu_count": reserved_gpus}
                
    return node_dict

if __name__ == "__main__":
    nodes = scontrol_show_nodes()
    scontrol_show_jobs(nodes)