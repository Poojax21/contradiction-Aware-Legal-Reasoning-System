import { useState, useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import { Loader2, RefreshCw, Info } from 'lucide-react'
import * as d3 from 'd3'
import { getGraph } from '../services/api'

export default function ContradictionGraph() {
  const [graphData, setGraphData] = useState({ nodes: [], edges: [] })
  const [loading, setLoading] = useState(true)
  const [selectedNode, setSelectedNode] = useState(null)

  const svgRef = useRef()
  const containerRef = useRef()

  useEffect(() => {
    fetchGraph()
  }, [])

  const fetchGraph = async () => {
    setLoading(true)
    try {
      const data = await getGraph()
      setGraphData(data)
    } catch (error) {
      console.error('Failed to fetch graph:', error)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (loading || !graphData.nodes || graphData.nodes.length === 0 || !containerRef.current) return;

    // Get container dimensions
    const container = containerRef.current;
    const width = container.offsetWidth;
    const height = 600;

    // Clear previous graph
    const svg = d3.select(svgRef.current)
      .attr('width', width)
      .attr('height', height);

    svg.selectAll("*").remove();

    // Create a main group for zoom/pan
    const mainG = svg.append('g').attr('class', 'main-g');

    // Zoom behavior
    const zoom = d3.zoom()
      .scaleExtent([0.1, 5])
      .on('zoom', (event) => {
        mainG.attr('transform', event.transform);
      });

    svg.call(zoom);

    // Prepare nodes and links
    const nodes = graphData.nodes.map(n => ({ ...n }));
    const links = graphData.edges.map(e => ({
      source: e.source,
      target: e.target,
      relationship: e.relationship,
      id: `${e.source}-${e.target}`
    }));

    // Color scheme
    const courtColors = {
      'Supreme Court': { primary: '#FF6B6B', secondary: '#FF8E53', glow: '#FF6B6B' },
      'High Court': { primary: '#4ECDC4', secondary: '#44A08D', glow: '#4ECDC4' },
      'House of Lords': { primary: '#A855F7', secondary: '#EC4899', glow: '#A855F7' },
      'Court of Appeals': { primary: '#F59E0B', secondary: '#EF4444', glow: '#F59E0B' },
      'District Court': { primary: '#3B82F6', secondary: '#8B5CF6', glow: '#3B82F6' },
      'Unknown': { primary: '#10B981', secondary: '#06B6D4', glow: '#10B981' }
    };

    const defs = svg.append('defs');
    Object.entries(courtColors).forEach(([court, colors], i) => {
      const gradient = defs.append('linearGradient')
        .attr('id', `gradient-${i}`)
        .attr('x1', '0%').attr('y1', '0%').attr('x2', '100%').attr('y2', '100%');
      gradient.append('stop').attr('offset', '0%').attr('style', `stop-color:${colors.primary};stop-opacity:1`);
      gradient.append('stop').attr('offset', '100%').attr('style', `stop-color:${colors.secondary};stop-opacity:1`);

      const filter = defs.append('filter').attr('id', `glow-${i}`)
        .attr('x', '-50%').attr('y', '-50%').attr('width', '200%').attr('height', '200%');
      filter.append('feGaussianBlur').attr('stdDeviation', '4').attr('result', 'coloredBlur');
      const feMerge = filter.append('feMerge');
      feMerge.append('feMergeNode').attr('in', 'coloredBlur');
      feMerge.append('feMergeNode').attr('in', 'SourceGraphic');
    });

    const getCourtColorIdx = (court) => {
      const keys = Object.keys(courtColors);
      const idx = keys.indexOf(court);
      return idx >= 0 ? idx : keys.indexOf('Unknown');
    };

    const relationshipColors = {
      'contradiction': '#ef4444',
      'citation': '#3b82f6',
      'support': '#10b981',
    };

    // Force simulation - Spread it all over the screen
    const simulation = d3.forceSimulation(nodes)
      .force('link', d3.forceLink(links)
        .id(d => d.id)
        .distance(220) // Increased distance
        .strength(0.4))
      .force('charge', d3.forceManyBody().strength(-1200)) // Stronger repelling
      .force('center', d3.forceCenter(width / 2, height / 2))
      .force('collision', d3.forceCollide().radius(90)); // Prevent overlapping

    // Draw elements inside mainG
    const linkGroup = mainG.append('g').attr('class', 'links');
    const nodeGroup = mainG.append('g').attr('class', 'nodes');
    const labelGroup = mainG.append('g').attr('class', 'labels');
    const edgeLabelGroup = mainG.append('g').attr('class', 'edge-labels-container');

    const link = linkGroup.selectAll('line')
      .data(links).enter().append('line')
      .attr('stroke', d => relationshipColors[d.relationship] || '#9ca3af')
      .attr('stroke-opacity', 0.6).attr('stroke-width', 2);

    links.forEach((lnk, idx) => {
      const color = relationshipColors[lnk.relationship] || '#9ca3af';
      defs.append('marker').attr('id', `arrow-${idx}`)
        .attr('viewBox', '0 -5 10 10').attr('refX', 68).attr('refY', 0)
        .attr('markerWidth', 6).attr('markerHeight', 6).attr('orient', 'auto')
        .append('path').attr('d', 'M0,-5L10,0L0,5').attr('fill', color);
    });
    link.attr('marker-end', (d, i) => `url(#arrow-${i})`);

    const edgeLabelBg = edgeLabelGroup.selectAll('rect')
      .data(links).enter().append('rect')
      .attr('fill', 'white').attr('stroke', d => relationshipColors[d.relationship] || '#9ca3af')
      .attr('stroke-width', 1).attr('rx', 4).attr('ry', 4).attr('opacity', 0.9);

    const edgeLabels = edgeLabelGroup.selectAll('text')
      .data(links).enter().append('text')
      .attr('font-size', '9px').attr('fill', d => relationshipColors[d.relationship] || '#9ca3af')
      .attr('font-weight', '600').attr('text-anchor', 'middle').attr('dy', 3)
      .text(d => d.relationship.toUpperCase());

    const node = nodeGroup.selectAll('ellipse')
      .data(nodes).enter().append('ellipse')
      .attr('rx', 65).attr('ry', 22)
      .attr('fill', (d) => `url(#gradient-${getCourtColorIdx(d.court)})`)
      .attr('stroke', d => courtColors[d.court]?.primary || courtColors['Unknown'].primary)
      .attr('stroke-width', 2).style('cursor', 'grab')
      .style('filter', (d) => `url(#glow-${getCourtColorIdx(d.court)})`)
      .call(d3.drag()
        .on('start', dragstarted)
        .on('drag', dragged)
        .on('end', dragended));

    const labels = labelGroup.selectAll('text')
      .data(nodes).enter().append('text')
      .attr('text-anchor', 'middle').attr('dy', 4).attr('font-size', '10px').attr('font-weight', '700')
      .attr('fill', 'white').style('pointer-events', 'none')
      .style('text-shadow', '0px 1px 2px rgba(0,0,0,0.5)')
      .text(d => d.case_name.length > 20 ? d.case_name.substring(0, 18) + '...' : d.case_name);

    node.on('mouseover', function (event, d) {
      d3.select(this).transition().duration(200).attr('rx', 70).attr('ry', 25).attr('stroke-width', 3);
      link.transition().duration(200).attr('stroke-opacity', lnk => (lnk.source.id === d.id || lnk.target.id === d.id) ? 1 : 0.1);
    }).on('click', function (event, d) {
      setSelectedNode(d);
    }).on('mouseout', function (event, d) {
      d3.select(this).transition().duration(200).attr('rx', 65).attr('ry', 22).attr('stroke-width', 2);
      link.transition().duration(200).attr('stroke-opacity', 0.6);
    });

    simulation.on('tick', () => {
      link.attr('x1', d => d.source.x).attr('y1', d => d.source.y).attr('x2', d => d.target.x).attr('y2', d => d.target.y);
      node.attr('cx', d => d.x).attr('cy', d => d.y);
      labels.attr('x', d => d.x).attr('y', d => d.y);
      edgeLabels.attr('x', d => (d.source.x + d.target.x) / 2).attr('y', d => (d.source.y + d.target.y) / 2);
      edgeLabelBg.each(function (d, i) {
        const textNode = edgeLabels.nodes()[i];
        if (textNode) {
          const bbox = textNode.getBBox();
          d3.select(this).attr('x', bbox.x - 4).attr('y', bbox.y - 2).attr('width', bbox.width + 8).attr('height', bbox.height + 4);
        }
      });
    });

    // Zoom to fit function
    const zoomToFit = () => {
      const bounds = mainG.node().getBBox();
      const parent = svg.node().parentElement;
      const fullWidth = parent.clientWidth;
      const fullHeight = parent.clientHeight;
      const width = bounds.width;
      const height = bounds.height;
      const midX = bounds.x + width / 2;
      const midY = bounds.y + height / 2;
      if (width === 0 || height === 0) return;

      const scale = 0.8 / Math.max(width / fullWidth, height / fullHeight);
      const translate = [fullWidth / 2 - scale * midX, fullHeight / 2 - scale * midY];

      svg.transition().duration(750).call(
        zoom.transform,
        d3.zoomIdentity.translate(translate[0], translate[1]).scale(scale)
      );
    };

    // Auto fit on completion
    simulation.on('end', zoomToFit);

    // Expose zoomToFit to window for the button
    window.resetGraphZoom = zoomToFit;

    function dragstarted(event, d) {
      if (!event.active) simulation.alphaTarget(0.3).restart();
      d.fx = d.x; d.fy = d.y;
      d3.select(this).style('cursor', 'grabbing');
    }
    function dragged(event, d) { d.fx = event.x; d.fy = event.y; }
    function dragended(event, d) {
      if (!event.active) simulation.alphaTarget(0);
      d.fx = null; d.fy = null;
      d3.select(this).style('cursor', 'grab');
    }

    return () => {
      simulation.stop();
      delete window.resetGraphZoom;
    };
  }, [graphData, loading]);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h2 className="text-lg font-semibold">Contradiction Graph</h2>
          <p className="text-sm text-gray-500">Legal Precedent Relationship Network</p>
        </motion.div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => window.resetGraphZoom && window.resetGraphZoom()}
            className="p-2 bg-gray-100 text-gray-600 rounded-lg hover:bg-gray-200 transition-colors flex items-center gap-2"
          >
            <RefreshCw className="w-4 h-4" />
            <span className="text-xs font-medium">Center & Fit</span>
          </button>
          <button
            onClick={fetchGraph}
            className="p-2 bg-blue-100 text-blue-600 rounded-lg hover:bg-blue-200 transition-colors"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.1 }}
          className="lg:col-span-3 bg-white rounded-xl shadow-sm border border-gray-100 overflow-hidden"
          ref={containerRef}
          style={{ height: '600px' }}
        >
          {loading ? (
            <div className="flex items-center justify-center h-full">
              <div className="text-center">
                <Loader2 className="w-8 h-8 animate-spin text-primary mx-auto mb-2" />
                <p className="text-sm text-gray-500">Calculating relationships...</p>
              </div>
            </div>
          ) : (
            <svg ref={svgRef} className="w-full h-full"></svg>
          )}
        </motion.div>

        {/* Legend & Details */}
        <div className="space-y-4">
          {selectedNode ? (
            <motion.div
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              className="card bg-primary/5 border-primary/20"
            >
              <div className="flex justify-between items-start mb-3">
                <h3 className="text-sm font-bold text-primary">Case Detail</h3>
                <button onClick={() => setSelectedNode(null)} className="text-gray-400 hover:text-gray-600">
                  <Info className="w-4 h-4" />
                </button>
              </div>
              <p className="text-sm font-bold mb-1">{selectedNode.case_name}</p>
              <div className="flex flex-wrap gap-2 mb-3">
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-primary/10 text-primary font-medium">
                  {selectedNode.court}
                </span>
                <span className="text-[10px] px-2 py-0.5 rounded-full bg-gray-100 text-gray-600 font-medium">
                  {selectedNode.year}
                </span>
              </div>
              <p className="text-xs text-gray-600 leading-relaxed">
                Explore the binding status and contradictions for this legal precedent.
              </p>
            </motion.div>
          ) : (
            <div className="card bg-gray-50 border-dashed border-gray-200 text-center py-8">
              <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center mx-auto mb-2">
                <Info className="w-5 h-5 text-gray-400" />
              </div>
              <p className="text-xs text-gray-500 px-4">Click any case to see specific details.</p>
            </div>
          )}

          {/* Legend */}
          <div className="card">
            <h3 className="text-sm font-medium mb-3">Court Hierarchy</h3>
            <div className="space-y-2">
              {[
                { court: 'Supreme Court', color: '#FF6B6B' },
                { court: 'High Court', color: '#4ECDC4' },
                { court: 'House of Lords', color: '#A855F7' },
                { court: 'Court of Appeals', color: '#F59E0B' },
                { court: 'District Court', color: '#3B82F6' },
              ].map((item) => (
                <div key={item.court} className="flex items-center gap-2">
                  <div
                    className="w-3 h-3 rounded-full"
                    style={{ backgroundColor: item.color }}
                  />
                  <span className="text-xs">{item.court}</span>
                </div>
              ))}
            </div>
          </div>

          <div className="card">
            <h3 className="text-sm font-medium mb-3">Precedent Types</h3>
            <div className="space-y-2">
              {[
                { type: 'contradiction', color: '#ef4444' },
                { type: 'citation', color: '#3b82f6' },
                { type: 'support', color: '#10b981' },
              ].map((item) => (
                <div key={item.type} className="flex items-center gap-2">
                  <div
                    className="w-5 h-0.5 rounded-full"
                    style={{ backgroundColor: item.color }}
                  />
                  <span className="text-xs font-medium capitalize">{item.type}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
