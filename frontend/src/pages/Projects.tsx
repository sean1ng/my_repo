/**
 * Projects page — list, create, and manage drainage design projects.
 */
import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card, Table, Button, Modal, Form, Input, Select, Tag, Space, Typography, Empty, message,
} from 'antd';
import { PlusOutlined, ProjectOutlined, ThunderboltOutlined } from '@ant-design/icons';

const { Title } = Typography;
const { TextArea } = Input;

interface ProjectItem {
  id: string;
  name: string;
  description?: string;
  location?: string;
  status: string;
  created_at: string;
}

export default function ProjectsPage() {
  const navigate = useNavigate();
  const [projects, setProjects] = useState<ProjectItem[]>([]);
  const [modalOpen, setModalOpen] = useState(false);
  const [form] = Form.useForm();

  const handleCreate = async (values: any) => {
    // TODO: actual API call
    message.success('项目创建成功');
    setModalOpen(false);
    form.resetFields();
  };

  const statusMap: Record<string, { color: string; label: string }> = {
    draft: { color: 'default', label: '草稿' },
    in_progress: { color: 'processing', label: '进行中' },
    completed: { color: 'success', label: '已完成' },
    archived: { color: 'warning', label: '已归档' },
  };

  const columns = [
    {
      title: '项目名称', dataIndex: 'name', key: 'name',
      render: (name: string, record: ProjectItem) => (
        <a onClick={() => navigate(`/projects/${record.id}/design`)}>{name}</a>
      ),
    },
    { title: '地点', dataIndex: 'location', key: 'location' },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 100,
      render: (s: string) => <Tag color={statusMap[s]?.color}>{statusMap[s]?.label}</Tag>,
    },
    {
      title: '创建时间', dataIndex: 'created_at', key: 'created_at', width: 180,
    },
    {
      title: '操作', key: 'actions', width: 200,
      render: (_: any, record: ProjectItem) => (
        <Space>
          <Button
            size="small"
            type="primary"
            icon={<ThunderboltOutlined />}
            onClick={() => navigate(`/projects/${record.id}/design`)}
          >
            设计
          </Button>
          <Button size="small">编辑</Button>
          <Button size="small" danger>删除</Button>
        </Space>
      ),
    },
  ];

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24 }}>
        <Title level={3} style={{ margin: 0 }}><ProjectOutlined /> 项目空间</Title>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
          新建项目
        </Button>
      </div>

      <Card>
        <Table
          columns={columns}
          dataSource={projects}
          rowKey="id"
          locale={{
            emptyText: (
              <Empty description="暂无项目">
                <Button type="primary" icon={<PlusOutlined />} onClick={() => setModalOpen(true)}>
                  创建第一个项目
                </Button>
              </Empty>
            ),
          }}
        />
      </Card>

      <Modal
        title="新建排水设计项目"
        open={modalOpen}
        onCancel={() => setModalOpen(false)}
        onOk={() => form.submit()}
        width={560}
      >
        <Form form={form} layout="vertical" onFinish={handleCreate}>
          <Form.Item name="name" label="项目名称" rules={[{ required: true }]}>
            <Input placeholder="如：某片区雨水管网改造工程" />
          </Form.Item>
          <Form.Item name="location" label="项目地点">
            <Input placeholder="如：上海市浦东新区" />
          </Form.Item>
          <Form.Item name="description" label="项目描述">
            <TextArea rows={3} placeholder="简要描述项目范围和设计需求..." />
          </Form.Item>
          <Form.Item name="design_return_period" label="设计重现期" initialValue={3}>
            <Select
              options={[
                { value: 1, label: '1年 (一般地区)' },
                { value: 2, label: '2年' },
                { value: 3, label: '3年 (重要地区)' },
                { value: 5, label: '5年 (重要干道)' },
                { value: 10, label: '10年 (特别重要)' },
              ]}
            />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  );
}
