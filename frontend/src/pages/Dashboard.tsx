/**
 * Dashboard / 工作台 — overview and quick actions.
 */
import { useNavigate } from 'react-router-dom';
import { Row, Col, Card, Statistic, Typography, Button, Space } from 'antd';
import {
  BookOutlined,
  ProjectOutlined,
  RobotOutlined,
  ThunderboltOutlined,
  PlusOutlined,
  SearchOutlined,
} from '@ant-design/icons';

const { Title, Paragraph } = Typography;

export default function DashboardPage() {
  const navigate = useNavigate();

  const quickActions = [
    { icon: <SearchOutlined />, title: '查询规范', desc: '搜索设计规范条文', path: '/standards', color: '#1677ff' },
    { icon: <RobotOutlined />, title: 'AI设计问答', desc: '向AI提问排水设计问题', path: '/ai-chat', color: '#52c41a' },
    { icon: <PlusOutlined />, title: '新建项目', desc: '创建排水设计项目', path: '/projects', color: '#fa8c16' },
    { icon: <ThunderboltOutlined />, title: '快速计算', desc: '雨水量/管径水力计算', path: '/ai-chat', color: '#722ed1' },
  ];

  return (
    <div>
      <Title level={3} style={{ marginBottom: 24 }}>工作台</Title>

      {/* Stats overview */}
      <Row gutter={[16, 16]} style={{ marginBottom: 32 }}>
        <Col xs={24} sm={12} lg={6}>
          <Card><Statistic title="规范库" value={0} prefix={<BookOutlined />} suffix="本" /></Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card><Statistic title="项目" value={0} prefix={<ProjectOutlined />} suffix="个" /></Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card><Statistic title="AI对话" value={0} prefix={<RobotOutlined />} suffix="次" /></Card>
        </Col>
        <Col xs={24} sm={12} lg={6}>
          <Card><Statistic title="生成图纸" value={0} prefix={<ThunderboltOutlined />} suffix="张" /></Card>
        </Col>
      </Row>

      {/* Quick actions */}
      <Title level={4} style={{ marginBottom: 16 }}>快捷操作</Title>
      <Row gutter={[16, 16]}>
        {quickActions.map((action) => (
          <Col xs={24} sm={12} lg={6} key={action.title}>
            <Card
              hoverable
              onClick={() => navigate(action.path)}
              style={{ borderLeft: `4px solid ${action.color}` }}
            >
              <Space direction="vertical">
                <span style={{ fontSize: 24, color: action.color }}>{action.icon}</span>
                <div>
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>{action.title}</div>
                  <Paragraph type="secondary" style={{ marginBottom: 0, fontSize: 13 }}>
                    {action.desc}
                  </Paragraph>
                </div>
              </Space>
            </Card>
          </Col>
        ))}
      </Row>

      {/* Recent activity placeholder */}
      <Card title="最近活动" style={{ marginTop: 24 }}>
        <Paragraph type="secondary">
          暂无活动记录。开始使用 💧 智能排水设计助手 进行规范查询或设计计算。
        </Paragraph>
      </Card>
    </div>
  );
}
