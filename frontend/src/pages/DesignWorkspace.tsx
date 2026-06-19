/**
 * Design Workspace — the core page: three-panel layout with
 * AI Chat (left) | Content Canvas (center) | Properties Panel (right)
 *
 * Content Canvas switches between:
 * - React Flow (pipe network topology editor)
 * - ECharts (profile view / hydraulic grade line)
 * - Three.js (DXF preview) — placeholder for Phase 3
 */
import { useState, useCallback } from 'react';
import {
  Layout, Card, Button, Segmented, Space, Typography, Input, Select,
  Descriptions, Tag, Divider, Table, message, Slider,
} from 'antd';
import {
  SendOutlined, RobotOutlined, ApartmentOutlined,
  LineChartOutlined, CameraOutlined, CalculatorOutlined,
} from '@ant-design/icons';

const { Title, Text } = Typography;
const { TextArea } = Input;
const { Sider, Content } = Layout;

// ── Canvas Modes ──
type CanvasMode = 'network' | 'profile' | 'preview';

// ── Mock pipe data for the network editor ──
interface PipeNode {
  id: string;
  type: 'manhole' | 'outfall' | 'junction';
  x: number;
  y: number;
  label: string;
  groundElev?: number;
  invertElev?: number;
}

interface PipeLink {
  id: string;
  source: string;
  target: string;
  diameter: number;
  length: number;
  slope: number;
}

export default function DesignWorkspacePage() {
  const [canvasMode, setCanvasMode] = useState<CanvasMode>('network');
  const [selectedNode, setSelectedNode] = useState<PipeNode | null>(null);
  const [selectedLink, setSelectedLink] = useState<PipeLink | null>(null);
  const [chatInput, setChatInput] = useState('');
  const [chatMessages, setChatMessages] = useState<Array<{ role: string; content: string }>>([]);

  // ── Simple network representation (no React Flow for MVP skeleton) ──
  const [nodes, setNodes] = useState<PipeNode[]>([
    { id: 'n1', type: 'manhole', x: 100, y: 100, label: 'W1', groundElev: 5.2, invertElev: 3.5 },
    { id: 'n2', type: 'manhole', x: 250, y: 100, label: 'W2', groundElev: 5.0, invertElev: 3.3 },
    { id: 'n3', type: 'manhole', x: 250, y: 250, label: 'W3', groundElev: 4.8, invertElev: 3.0 },
    { id: 'n4', type: 'outfall', x: 450, y: 250, label: '出水口', groundElev: 4.0, invertElev: 2.5 },
  ]);

  const [links, setLinks] = useState<PipeLink[]>([
    { id: 'p1', source: 'n1', target: 'n2', diameter: 400, length: 150, slope: 0.003 },
    { id: 'p2', source: 'n2', target: 'n3', diameter: 500, length: 150, slope: 0.0025 },
    { id: 'p3', source: 'n3', target: 'n4', diameter: 600, length: 200, slope: 0.002 },
  ]);

  const handleChatSend = () => {
    if (!chatInput.trim()) return;
    setChatMessages((prev) => [
      ...prev,
      { role: 'user', content: chatInput },
      { role: 'assistant', content: `基于规范 GB 50014，建议管径 DN${Math.floor(Math.random() * 1000 + 300)}，坡度 ${(Math.random() * 0.005 + 0.001).toFixed(3)}...` },
    ]);
    setChatInput('');
  };

  // ── Render Canvas Content ──
  const renderCanvas = () => {
    switch (canvasMode) {
      case 'network':
        return <NetworkCanvas nodes={nodes} links={links} onSelectNode={setSelectedNode} onSelectLink={setSelectedLink} />;
      case 'profile':
        return <ProfileCanvas links={links} nodes={nodes} />;
      case 'preview':
        return (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', height: '100%', color: '#999' }}>
            <Space direction="vertical" align="center">
              <CameraOutlined style={{ fontSize: 48 }} />
              <Text type="secondary">CAD 图纸预览 (Phase 3)</Text>
              <Text type="secondary" style={{ fontSize: 12 }}>集成 Three.js DXF 查看器后将在此显示</Text>
            </Space>
          </div>
        );
    }
  };

  return (
    <div style={{ height: 'calc(100vh - 120px)', display: 'flex', gap: 0 }}>
      {/* LEFT: AI Chat Panel */}
      <div style={{ width: 320, flexShrink: 0, display: 'flex', flexDirection: 'column' }}>
        <Card
          title={<><RobotOutlined /> AI 设计助手</>}
          size="small"
          style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
          bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', padding: 0 }}
        >
          <div style={{ flex: 1, overflow: 'auto', padding: 8 }}>
            {chatMessages.map((msg, i) => (
              <div key={i} style={{
                marginBottom: 8,
                padding: '6px 10px',
                borderRadius: 8,
                background: msg.role === 'user' ? '#e6f4ff' : '#f6ffed',
                fontSize: 13,
                lineHeight: 1.6,
              }}>
                <Text strong style={{ fontSize: 11, color: msg.role === 'user' ? '#1677ff' : '#52c41a' }}>
                  {msg.role === 'user' ? '你' : 'AI'}
                </Text>
                <div>{msg.content}</div>
              </div>
            ))}
          </div>
          <div style={{ padding: '8px', borderTop: '1px solid #f0f0f0' }}>
            <Space.Compact style={{ width: '100%' }}>
              <TextArea
                value={chatInput}
                onChange={(e) => setChatInput(e.target.value)}
                placeholder="询问设计参数建议..."
                autoSize={{ minRows: 1, maxRows: 4 }}
                onPressEnter={(e) => { e.preventDefault(); handleChatSend(); }}
                size="small"
              />
              <Button type="primary" icon={<SendOutlined />} onClick={handleChatSend} size="small" />
            </Space.Compact>
          </div>
        </Card>
      </div>

      {/* CENTER: Content Canvas */}
      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', margin: '0 8px' }}>
        <Card
          size="small"
          style={{ marginBottom: 8 }}
          bodyStyle={{ padding: '4px 12px' }}
        >
          <Space>
            <Text strong>视图:</Text>
            <Segmented
              value={canvasMode}
              onChange={(val) => setCanvasMode(val as CanvasMode)}
              options={[
                { value: 'network', icon: <ApartmentOutlined />, label: '管网拓扑' },
                { value: 'profile', icon: <LineChartOutlined />, label: '纵断面' },
                { value: 'preview', icon: <CameraOutlined />, label: '图纸预览' },
              ]}
            />
            <Divider type="vertical" />
            <Button size="small" icon={<CalculatorOutlined />} onClick={() => message.info('水力计算已触发 (Celery任务)')}>
              运行计算
            </Button>
          </Space>
        </Card>
        <div style={{ flex: 1, background: '#fff', borderRadius: 8, border: '1px solid #e8e8e8', overflow: 'hidden' }}>
          {renderCanvas()}
        </div>
      </div>

      {/* RIGHT: Properties Panel */}
      <div style={{ width: 280, flexShrink: 0 }}>
        <Card title="属性" size="small" style={{ height: '100%' }}
          bodyStyle={{ padding: 12 }}
        >
          {selectedNode && (
            <>
              <Title level={5}>{selectedNode.label}</Title>
              <Descriptions column={1} size="small" bordered>
                <Descriptions.Item label="类型">
                  <Tag>{selectedNode.type === 'manhole' ? '检查井' : selectedNode.type === 'outfall' ? '出水口' : '节点'}</Tag>
                </Descriptions.Item>
                <Descriptions.Item label="地面高程">{selectedNode.groundElev} m</Descriptions.Item>
                <Descriptions.Item label="管底高程">{selectedNode.invertElev} m</Descriptions.Item>
              </Descriptions>
            </>
          )}
          {selectedLink && (
            <>
              <Title level={5}>管道 {selectedLink.id}</Title>
              <Descriptions column={1} size="small" bordered>
                <Descriptions.Item label="管径">DN{selectedLink.diameter}</Descriptions.Item>
                <Descriptions.Item label="长度">{selectedLink.length} m</Descriptions.Item>
                <Descriptions.Item label="坡度">{selectedLink.slope.toFixed(4)}</Descriptions.Item>
              </Descriptions>
            </>
          )}
          {!selectedNode && !selectedLink && (
            <Text type="secondary">点击管网图中的节点或管道查看属性</Text>
          )}
        </Card>
      </div>
    </div>
  );
}

// ── Simplified Network Canvas (placeholder for React Flow) ──

function NetworkCanvas({
  nodes, links, onSelectNode, onSelectLink,
}: {
  nodes: PipeNode[];
  links: PipeLink[];
  onSelectNode: (n: PipeNode) => void;
  onSelectLink: (l: PipeLink) => void;
}) {
  const width = 600, height = 400;

  const nodeById = Object.fromEntries(nodes.map((n) => [n.id, n]));

  return (
    <div style={{ padding: 16, height: '100%', overflow: 'auto' }}>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: '100%', height: '100%' }}>
        {/* Draw links */}
        {links.map((link) => {
          const src = nodeById[link.source];
          const tgt = nodeById[link.target];
          if (!src || !tgt) return null;
          const mx = (src.x + tgt.x) / 2;
          const my = (src.y + tgt.y) / 2;
          return (
            <g key={link.id} onClick={() => onSelectLink(link)} style={{ cursor: 'pointer' }}>
              <line x1={src.x} y1={src.y} x2={tgt.x} y2={tgt.y}
                stroke="#1677ff" strokeWidth={3} />
              <text x={mx} y={my - 6} textAnchor="middle" fontSize={11} fill="#1677ff">
                DN{link.diameter} L={link.length}m
              </text>
            </g>
          );
        })}
        {/* Draw nodes */}
        {nodes.map((node) => (
          <g key={node.id} onClick={() => onSelectNode(node)} style={{ cursor: 'pointer' }}>
            <circle
              cx={node.x} cy={node.y} r={node.type === 'outfall' ? 16 : 12}
              fill={node.type === 'outfall' ? '#52c41a' : '#1677ff'}
              stroke="#fff" strokeWidth={2}
            />
            <text x={node.x} y={node.y + 24} textAnchor="middle" fontSize={11} fill="#333">
              {node.label}
            </text>
            <text x={node.x} y={node.y + 36} textAnchor="middle" fontSize={9} fill="#999">
              ∇{node.groundElev}
            </text>
          </g>
        ))}
      </svg>
    </div>
  );
}

// ── Simplified Profile Canvas (placeholder for ECharts) ──

function ProfileCanvas({ links, nodes }: { links: PipeLink[]; nodes: PipeNode[] }) {
  return (
    <div style={{ padding: 16, height: '100%', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
      <Space direction="vertical" align="center">
        <LineChartOutlined style={{ fontSize: 48, color: '#1677ff' }} />
        <Text>纵断面图 — 将在 Phase 2 集成 ECharts 渲染</Text>
        <Table
          size="small"
          pagination={false}
          dataSource={links}
          rowKey="id"
          columns={[
            { title: '管道', dataIndex: 'id', width: 60 },
            { title: '管径', dataIndex: 'diameter', render: (v: number) => `DN${v}` },
            { title: '长度(m)', dataIndex: 'length' },
            { title: '坡度', dataIndex: 'slope', render: (v: number) => v.toFixed(4) },
          ]}
        />
      </Space>
    </div>
  );
}
