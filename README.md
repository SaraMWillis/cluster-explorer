# Cluster Explorer

This project is still very much in beta. It's a shiny redesign of a separate CLI that I made called [nodes-busy](https://github.com/SaraMWillis/slurm-wrappers) that I got partway through refactoring, then dropped the ball on. 

For a redesign, I wanted to:

1) Refactor the original code to make use of the json Slurm scontrol output rather than relying solely on parsing human-readable strings (blech).
2) Implement a system configuration yaml file to make the whole project more portable, with a particular emphasis on using a simplified regex for GPU formatting since this has been one of the biggest headaches with maintenance.
3) Make the whole thing a web app. I still regularly make use of the CLI on our systems (a majorly refactored version that isn't currently in the git repo. I'll hopefully get around to dealing with that at some point...). However, I wanted to try to set up something that could be integrated with Open OnDemand.

## Running the Application

Currently, the app is in the development stage. It's built with Flask (I've been using Python 3.11 for development) and can be run on an HPC node that uses the Slurm scheduling system:

```bash
cd cluster-explorer
python3 -m venv --system-site-packages .venv
. .venv/bin/activate
pip install flask
flask run
```

To view the application, open a web browser with URL `localhost:5000`. For example, I run this on a compute node, then tunnel to the compute node with port forwarding:

```
ssh -L 5000:localhost:5000 <username>@<compute-node>
```
and open a web browser on my local machine.

## Current State

The current application displays a labeled usage bar for each node on an HPC cluster. There is one bar for CPU usage and one bar for GPU usage (if applicable). The bars display the current hardware usage of each node and sorts the nodes by usage. The program comes with a yaml file that can be used to sort nodes into different types based on their properties (more information available on this further down on the page).

Below shows the default view:

<img width="1175" height="640" alt="standard_view" src="https://github.com/user-attachments/assets/1aca5a15-4016-47c8-b7b3-615f2967b459" />

There are filters that can be used to highlight resources that are in use by a given partition, or by a given user. When both a user and partition are supplied, the resources of the intersection of those (i.e., by the given user using the selected partition) are highlighted. There is an option to filter your results to only display the nodes containing highlighted resources:

<img width="1279" height="736" alt="filtered_view" src="https://github.com/user-attachments/assets/f0524400-5c6f-48d7-8b5d-4ce47b4befff" />

I am currently working on an option to click a node to display more detailed information about it:

<img width="1224" height="735" alt="single-node-view" src="https://github.com/user-attachments/assets/ff91b502-d1fe-4ee6-8216-a0c4dfda0f43" />

These features are all in the beta stage. I'll include planned developments below.

## Future Plans

- [ ] The colors are in their preliminary stages. I'd like to work on getting these squared away to make the application and highlighting as easy to parse as possible.
- [ ] I need to update `scontrol.py` to collect job information to include in the individual node display.
- [ ] I'm considering adding the option to select multiple partitions, which will require multiple colors. I'm not sure whether this will be a useful feature or not.
- [ ] The node sorting and annotation functions need work. I want to make the yaml file more flexible by allowing different types of comparisons to classify node types. As an example, here's how our high memory nodes are classified:

```yaml
high_memory:
  name: "High Memory Nodes"
  sc_node_field: "features"
  sc_node_field_type: "set"
  sc_node_format: "hi_mem"
  sc_node_comparison: "in"
```
this directs the application to search the output of `scontrol show nodes --all --yaml` for the dictionary key `features`, defines the value of that key as a set, and instructs it to look for the string `hi_mem` in that set. I want to make it so you can define the value type as multiple object types (e.g., string, int, etc), and add multiple comparison types (e.g., equals, subset, etc.). Right now, I only have the things defined that I explicitly need for my use cases which makes this less flexible/portable than I'd like.

- [ ] Eventually, I want to work on making this integrate with Open OnDemand so our community can use it. This will require certain changes to the current workflow. The one in particular I have in mind is having the application refresh the system data every 10 minutes or so, making it so it doesn't refresh whenever a user opens the application (essentially DDoSing our system). 


## The yaml File

As stated, this project is very much in beta. Right now, the yaml file that allows for custom configuration looks like:

```yaml
node_types:
    default: 
        name: "Standard Nodes"
    gpu_nodes:
        name: "GPU Nodes"
        sc_node_field: "gres"
        sc_node_usage_field: "gres_used"
        sc_node_format:
            - "gpu:volta?(*)" 
            - "gpu:nvidia_a100_80gb_pcie_3g.40gb?(*)"
    high_memory:
        name: "High Memory Nodes"
        sc_node_field: "features"
        sc_node_field_type: "set"
        sc_node_format: "hi_mem"
        sc_node_comparison: "in"
job_settings:
    gpu_field: "tres_per_node"
    gpu_format:
        - "gpu:volta?(*)" 
        - "gpu:nvidia_a100_80gb_pcie_3g.40gb?(*)"
        - "gres/gpu:volta?"
        - "gres/gpu?"
        - "gres/gpu:nvidia_a100_80gb_pcie_3g.40gb?"
node_annotations: 
    buy_in:
        sc_field: "partitions"
        sc_field_type: "set"
        sc_comparison: "equals"
        sc_format: 
            - "high_priority"
            - "windfall"
        annotation: "+"
        legend: "Buy-in nodes. Only accept high priority and windfall jobs."
    gpu_buy_in:
        sc_field: "partitions"
        sc_field_type: "set"
        sc_comparison: "equals"
        "sc_format":
            - "gpu_high_priority"
            - "gpu_windfall"
        annotation: "+"
        legend: "Buy-in nodes. Only accept high priority and windfall jobs."
```

This allows the user to annotate nodes and sort them based on certain criteria. For example, our GPU nodes are defined with the following:

```yaml
gpu_nodes:
  name: "GPU Nodes"
  sc_node_field: "gres"
  sc_node_usage_field: "gres_used"
  sc_node_format:
    - "gpu:volta?(*)" 
    - "gpu:nvidia_a100_80gb_pcie_3g.40gb?(*)"
```

which directs the system to look in the `scontrol show nodes --all --yaml` output for the key `gres` to determine whether a node has GPUs or not. The usage is defined by the key `gres_used`, and the formatting for both essentially is a simplified regex (compiled to actual regex when the application is run). Since GPU usage and definitions can vary so wildly, I wanted to give myself less work by allowing myself to use more of a wildcard approach to counting GPUs. I'll include more detailed information on how this works once I get further into the project. 
