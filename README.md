# Cluster Explorer

## Documentation

I'm currently working on creating a Zensical site to document usage, installation, OnDemand Integration, and customization. The site currently hosts a demo of the app so you can tinker with it using sample data. This site is incomplete as I'm actively working to add content. The site can be found here: https://saramwillis.github.io/cluster-explorer-docs/

## Overview 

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

Below shows the default view of the header, dashboard, and numerical overview:

<img width="1473" height="754" alt="Screenshot 2026-12-07 at 4 06 58 PM" src="https://github.com/user-attachments/assets/0f3a06da-d51c-4616-a598-0efff9736da0" />

There are filters that can be used to highlight resources that are in use by a given partition, or by a given user. When both a user and partition are supplied, the resources of the intersection of those (i.e., the given user using the selected partition) are highlighted. There is an option to filter your results to only display the nodes containing highlighted resources, as well as to exclude any down/draining nodes and fully utilized nodes. For example, querying the `gpu_standard` partition on our cluster, and excluding all non-matching resources:

<img width="1407" height="598" alt="Screenshot 2026-12-07 at 4 09 23 PM" src="https://github.com/user-attachments/assets/6a76da8e-c1fd-4b5a-a78c-870ac8673819" />

A recent addition is the ability to click on a node in the node view to get more detailed information:

<img width="836" height="802" alt="Screenshot 2026-12-07 at 4 11 33 PM" src="https://github.com/user-attachments/assets/de7e99ed-42d7-4408-9b87-d976dca4bcb4" />

The jobs are sorted by expected end date so users can get a feel for when resources might be opening up on specific hardware. 

## Future Plans

- [ ] The colors are in their preliminary stages. I'd like to work on getting these squared away to make the application and highlighting as easy to parse as possible.
- [x] I need to update `scontrol.py` to collect job information to include in the individual node display.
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



