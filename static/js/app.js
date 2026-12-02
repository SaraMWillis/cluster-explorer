
document.addEventListener("DOMContentLoaded", function () {

    const partitionSelect = document.getElementById("partition");
    const usernameInput = document.getElementById("username");
    const showMatchingNodes = document.getElementById("show-matching-nodes");

    const nodeModal = document.getElementById("node-modal");
    const modalNodeName = document.getElementById("modal-node-name");
    const modalNodeDetails = document.getElementById("modal-node-details");
    const modalClose = document.getElementById("modal-close");

    const nodes = document.querySelectorAll(".node");
    const sections = document.querySelectorAll(".node-section");

    // ---- Node details modal ----

    function openNodeModal(node) {

        const nodeName = node.dataset.nodeName;
        modalNodeName.textContent = nodeName;

        const state = node.dataset.nodeState;
        const type = node.dataset.nodeType;
        const reason = node.dataset.nodeReason;
        const features = JSON.parse(node.dataset.nodeFeatures);
        const gres = node.dataset.nodeGres;
        const annotation = node.dataset.nodeAnnotation;

        const totalCpus = Number(node.dataset.totalCpus);
        const allocatedCpus = Number(node.dataset.allocatedCpus);
        const cpuUtilization = Number(node.dataset.utilization);

        const totalGpus = Number(node.dataset.totalGpus);
        const allocatedGpus = Number(node.dataset.allocatedGpus);
        const gpuUtilization = node.dataset.gpuUtilization;

        modalNodeDetails.innerHTML = `
            <h3>Overview</h3>

            <div class="detail-grid">
                <div>
                    <span class="detail-label">State</span>
                    <span>${state}</span>
                </div>
                <div>
                    <span class="detail-label">Node Type</span>
                    <span>${type}</span>
                </div>
                <div>
                    <span class="detail-label">Annotation</span>
                    <span>${annotation || "None"}</span>
                </div>
                <div>
                    <span class="detail-label">Reason</span>
                    <span>${reason || "None"}</span>
                </div>
            </div>

            <h3>Hardware</h3>

            <div class="detail-grid">
                <div>
                    <span class="detail-label">CPUs</span>
                    <span>${allocatedCpus} / ${totalCpus}</span>
                </div>
                <div>
                    <span class="detail-label">CPU Utilization</span>
                    <span>${cpuUtilization.toFixed(2)}%</span>
                </div>
                <div>
                    <span class="detail-label">GPUs</span>
                    <span>${allocatedGpus} / ${totalGpus}</span>
                </div>
                <div>
                    <span class="detail-label">GPU Utilization</span>
                    <span>${gpuUtilization !== "" ? Number(gpuUtilization).toFixed(1) + "%" : "N/A"}</span>
                </div>
                <div>
                    <span class="detail-label">GRES</span>
                    <span>${gres || "None"}</span>
                </div>
                <div>
                    <span class="detail-label">Features</span>
                    <span>${features.join(", ") || "None"}</span>
                </div>
            </div>
        `;

        nodeModal.style.display = "flex";
    }


    function closeNodeModal() {
        nodeModal.style.display = "none";
    }


    // ---- Modal event listeners ----

    nodes.forEach(function (node) {
        node.addEventListener("click", function () {
            openNodeModal(node);
        });
    });

    modalClose.addEventListener("click", closeNodeModal);

    nodeModal.addEventListener("click", function (event) {
        if (event.target === nodeModal) {
            closeNodeModal();
        }
    });

    document.addEventListener("keydown", function (event) {
        if (event.key === "Escape") {
            closeNodeModal();
        }
    });

    function updateBars() {

        const selectedPartition = partitionSelect.value;
        const selectedUser = usernameInput.value.trim();
        const filterEnabled = showMatchingNodes.checked;


        // ---- Process each node ----

        nodes.forEach(function (node) {

            const partitions = JSON.parse(node.dataset.partitions);
            const users = JSON.parse(node.dataset.users);


            // ---- Determine highlighted allocation ----

            let selectedAllocation = { cpu: 0, gpu: 0 };

            if (selectedUser && selectedPartition) {

                // A specific user within a specific partition
                selectedAllocation =
                    users[selectedUser]?.[selectedPartition] || selectedAllocation;

            } else if (selectedUser) {

                // All allocations belonging to a specific user
                selectedAllocation =
                    users[selectedUser]?.total || selectedAllocation;

            } else if (selectedPartition) {

                // All allocations belonging to a specific partition
                selectedAllocation =
                    partitions[selectedPartition] || selectedAllocation;

            }


            // ---- CPU utilization ----

            const totalCpus = Number(node.dataset.totalCpus);
            const allocatedCpus = Number(node.dataset.allocatedCpus);

            const selectedCpus = Number(selectedAllocation.cpu || 0);
            const otherCpus = allocatedCpus - selectedCpus;

            const selectedCpuWidth = (selectedCpus / totalCpus) * 100;
            const otherCpuWidth = (otherCpus / totalCpus) * 100;

            node.querySelector(".cpu-utilization .selected-allocation").style.width =
                selectedCpuWidth + "%";

            node.querySelector(".cpu-utilization .other-allocation").style.width =
                otherCpuWidth + "%";


            // ---- GPU utilization ----

            const totalGpus = Number(node.dataset.totalGpus);
            const allocatedGpus = Number(node.dataset.allocatedGpus);

            const selectedGpus = Number(selectedAllocation.gpu || 0);
            const otherGpus = allocatedGpus - selectedGpus;

            // Standard nodes have no GPU bar, so skip the bar calculations.
            if (totalGpus > 0) {

                const selectedGpuWidth = (selectedGpus / totalGpus) * 100;
                const otherGpuWidth = (otherGpus / totalGpus) * 100;

                node.querySelector(".gpu-utilization .selected-allocation").style.width =
                    selectedGpuWidth + "%";

                node.querySelector(".gpu-utilization .other-allocation").style.width =
                    otherGpuWidth + "%";
            }


            // ---- Node filtering ----

            const hasMatchingAllocation = selectedCpus > 0 || selectedGpus > 0;

            const hasSelection = selectedPartition !== "" || selectedUser !== "";

            const shouldHide =
                filterEnabled &&
                hasSelection &&
                !hasMatchingAllocation;

            node.style.display = shouldHide ? "none" : "";

        });


        // ---- Hide empty node sections ----

        sections.forEach(function (section) {

            const sectionNodes = section.querySelectorAll(".node");

            const hasVisibleNodes = Array.from(sectionNodes).some(
                function (node) {
                    return node.style.display !== "none";
                }
            );

            section.style.display = hasVisibleNodes ? "" : "none";

        });

    }


    // ---- Event listeners ----

    partitionSelect.addEventListener("change", updateBars);
    usernameInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter") {
        updateBars();
    }
    });
    showMatchingNodes.addEventListener("change", updateBars);


    // ---- Initial display ----

    updateBars();

});
