<template>
  <div class="app-container">
    <!-- Main Interactive Graph Canvas -->
    <div id="cy">
      <div v-if="loading" class="loading-state">
        Assembling Logistic Factory Data...
      </div>
      
      <!-- Real-time Filter & Search Input Box -->
      <div v-if="!loading" class="search-overlay">
        <input 
          type="text" 
          v-model="searchQuery" 
          @input="executeSearch" 
          placeholder="Search technology..." 
          class="search-bar"
        />
      </div>
    </div>

    <!-- Right Side Information Drawer -->
    <div class="info-sidebar">
      <div v-if="selectedTech">
        <h2 class="tech-title">{{ selectedTech.label }}</h2>
        <p><strong>System ID:</strong> <code>{{ selectedTech.id }}</code></p>
        <p><strong>Research Duration:</strong> {{ selectedTech.energyCost }}s</p>
        
        <h3>Required Science Packs:</h3>
        <div class="badge-container">
          <span v-for="pack in selectedTech.packs" :key="pack" class="science-badge">
            {{ pack }}
          </span>
        </div>
      </div>
      <div v-else class="empty-state">
        Select a technology node in the network map to view its prerequisites and metrics.
      </div>
    </div>
  </div>
</template>

<script>
import { ref, onMounted } from 'vue';
import cytoscape from 'cytoscape';
import dagre from 'cytoscape-dagre';

// Inject the layout math library extension into Cytoscape
cytoscape.use(dagre);

export default {
  name: 'App',
  setup() {
    const loading = ref(true);
    const searchQuery = ref('');
    const selectedTech = ref(null);
    let cy = null; // Instanced locally to keep rendering responsive

    const loadGraph = async () => {
      try {
        // Fetch the static data bundle from our public folder
        const response = await fetch('./data.json');
        const graphData = await response.json();
        loading.value = false;

        // Allow Vue a brief window to paint DOM elements before initializing the canvas
        setTimeout(() => {
          cy = cytoscape({
            container: document.getElementById('cy'),
            elements: graphData,
            boxSelectionEnabled: false,
            style: [
              {
                selector: 'node',
                style: {
                  'background-color': '#2a2a2a',
                  'label': 'data(label)',
                  'color': '#ccc',
                  'font-size': '11px',
                  'text-valign': 'bottom',
                  'text-margin-y': '6px',
                  'width': '35px',
                  'height': '35px',
                  'shape': 'round-rectangle',
                  'border-width': '2px',
                  'border-color': '#555'
                }
              },
              {
                selector: 'edge',
                style: {
                  'width': 2,
                  'line-color': '#333',
                  'target-arrow-color': '#333',
                  'target-arrow-shape': 'triangle',
                  'curve-style': 'bezier'
                }
              },
              {
                selector: '.highlighted',
                style: {
                  'border-color': '#e67e22',
                  'line-color': '#e67e22',
                  'target-arrow-color': '#e67e22',
                  'color': '#fff',
                  'width': 3
                }
              },
              {
                selector: '.dimmed',
                style: { 'opacity': 0.15 }
              }
            ],
            layout: {
              name: 'dagre',
              rankDir: 'LR', // Left-to-Right hierarchical flow layout
              nodeSep: 45,
              rankSep: 90
            }
          });

          // Setup selection hooks to bind back into Vue state properties
          cy.on('tap', 'node', (evt) => {
            const node = evt.target;
            selectedTech.value = {
              id: node.id(),
              label: node.data('label'),
              packs: node.data('packs'),
              energyCost: node.data('energyCost') || 60
            };

            cy.elements().removeClass('highlighted dimmed');
            node.addClass('highlighted');
            node.predecessors().addClass('highlighted');
          });

          cy.on('tap', (evt) => {
            if (evt.target === cy) {
              selectedTech.value = null;
              cy.elements().removeClass('highlighted dimmed');
            }
          });
        }, 50);

      } catch (err) {
        console.error("Error setting up technology grid:", err);
      }
    };

    const executeSearch = () => {
      if (!cy) return;
      const q = searchQuery.value.toLowerCase().trim();
      cy.elements().removeClass('dimmed highlighted');
      
      if (q === '') return;

      const matches = cy.nodes().filter(node => {
        return (node.data('label') || '').toLowerCase().includes(q) || node.id().toLowerCase().includes(q);
      });

      if (matches.length > 0) {
        const structuralDifference = cy.elements().difference(matches.union(matches.connectedEdges()));
        structuralDifference.addClass('dimmed');
        matches.addClass('highlighted');
        cy.animate({ center: { eles: matches.first() }, zoom: 0.85 }, { duration: 250 });
      }
    };

    onMounted(() => {
      loadGraph();
    });

    return { loading, searchQuery, selectedTech, executeSearch };
  }
};
</script>

<style>
body, html {
  margin: 0; padding: 0; width: 100%; height: 100%;
  background-color: #121212; overflow: hidden;
}
.app-container {
  display: flex; width: 100vw; height: 100vh;
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
}
#cy {
  flex-grow: 1; height: 100%; position: relative; background-color: #151515;
}
.search-overlay {
  position: absolute; top: 20px; left: 20px; z-index: 10; width: 260px;
}
.search-bar {
  width: 100%; padding: 10px; border-radius: 4px; border: 1px solid #444;
  background-color: #222; color: #fff; box-sizing: border-box;
}
.search-bar:focus { outline: 1px solid #e67e22; }
.info-sidebar {
  width: 320px; background-color: #1a1a1a; border-left: 1px solid #2d2d2d;
  padding: 20px; box-sizing: border-box; color: #e0e0e0; z-index: 5;
}
.tech-title { color: #e67e22; margin-top: 0; }
.science-badge {
  display: inline-block; background-color: #2b2b2b; border: 1px solid #444;
  padding: 4px 8px; margin: 4px; border-radius: 4px; font-size: 11px;
}
.loading-state {
  position: absolute; top: 50%; left: 50%; transform: translate(-50%, -50%);
  color: #e67e22; font-size: 18px;
}
.empty-state {
  color: #666; text-align: center; margin-top: 40%; font-style: italic;
}
</style>