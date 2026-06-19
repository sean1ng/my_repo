/**
 * Standards library — browse, search, and view design standards.
 */
import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Card, Table, Input, Tag, Space, Typography, Collapse, Spin, Empty, message, Upload, Button,
} from 'antd';
import {
  SearchOutlined, UploadOutlined, BookOutlined,
  SafetyCertificateOutlined, FileTextOutlined,
} from '@ant-design/icons';
import { standardsAPI, type StandardItem, type SpecSearchResult } from '../services/api';

const { Title } = Typography;
const { Search } = Input;

export default function StandardsPage() {
  const [standards, setStandards] = useState<StandardItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [searchResult, setSearchResult] = useState<SpecSearchResult | null>(null);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    loadStandards();
  }, []);

  const loadStandards = async () => {
    setLoading(true);
    try {
      const { data } = await standardsAPI.list();
      setStandards(data);
    } catch {
      message.error('加载规范列表失败');
    } finally {
      setLoading(false);
    }
  };

  const handleSearch = async (query: string) => {
    if (!query.trim()) return;
    setSearching(true);
    try {
      const { data } = await standardsAPI.search(query);
      setSearchResult(data);
    } catch {
      message.error('规范检索失败');
    } finally {
      setSearching(false);
    }
  };

  const columns = [
    { title: '标准编号', dataIndex: 'code', key: 'code', width: 160, render: (c: string) => <Tag color="blue">{c}</Tag> },
    { title: '标准名称', dataIndex: 'title', key: 'title', ellipsis: true },
    {
      title: '类别', dataIndex: 'category', key: 'category', width: 100,
      render: (c: string) => {
        const map: Record<string, { color: string; label: string }> = {
          national: { color: 'red', label: '国标' },
          industry: { color: 'orange', label: '行标' },
          local: { color: 'green', label: '地方' },
          reference: { color: 'default', label: '参考' },
        };
        return <Tag color={map[c]?.color}>{map[c]?.label || c}</Tag>;
      },
    },
    {
      title: '条款数', dataIndex: 'chunk_count', key: 'chunk_count', width: 80,
    },
    {
      title: '状态', dataIndex: 'status', key: 'status', width: 80,
      render: (s: string) => <Tag>{s === 'published' ? '已发布' : s}</Tag>,
    },
  ];

  return (
    <div>
      <Title level={3}><BookOutlined /> 规范库</Title>

      {/* Search bar */}
      <Card style={{ marginBottom: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Search
            placeholder="搜索规范条文，如：雨水管最小管径要求..."
            allowClear
            enterButton={<><SearchOutlined /> 检索</>}
            size="large"
            onSearch={handleSearch}
            loading={searching}
          />
          <Upload
            accept=".pdf,.docx,.txt,.md"
            showUploadList={false}
            customRequest={async (options) => {
              const file = options.file as File;
              try {
                const { data } = await standardsAPI.upload(file, '');
                message.success(`上传成功: ${file.name}, 生成 ${data.chunks_created} 个条目`);
                loadStandards();
              } catch {
                message.error('上传失败');
              }
            }}
          >
            <Button icon={<UploadOutlined />}>上传规范文档</Button>
          </Upload>
        </Space>
      </Card>

      {/* Search results */}
      {searchResult && (
        <Card
          title={`检索结果: "${searchResult.query}" (${searchResult.processing_time_ms}ms)`}
          style={{ marginBottom: 16 }}
          extra={<Button size="small" onClick={() => setSearchResult(null)}>清除</Button>}
        >
          <div style={{ whiteSpace: 'pre-wrap', marginBottom: 16, lineHeight: 1.8 }}>
            {searchResult.answer}
          </div>

          {searchResult.citations.length > 0 && (
            <Collapse
              items={[{
                key: 'citations',
                label: `引用条文 (${searchResult.citations.length} 条)`,
                children: searchResult.citations.map((cit, i) => (
                  <Card key={i} size="small" style={{ marginBottom: 8 }}
                    extra={cit.is_mandatory ? <Tag color="red"><SafetyCertificateOutlined /> 强制性</Tag> : null}
                  >
                    <p><Text strong>【{cit.standard_code}】</Text> {cit.standard_title}</p>
                    {cit.clause_number && <p><Tag>{cit.clause_number}</Tag></p>}
                    <p style={{ marginBottom: 0 }}>{cit.content}</p>
                  </Card>
                )),
              }]}
            />
          )}
        </Card>
      )}

      {/* Standards table */}
      <Card title={`规范列表 (${standards.length} 本)`}>
        <Table
          columns={columns}
          dataSource={standards}
          rowKey="id"
          loading={loading}
          locale={{ emptyText: <Empty description="暂无规范数据，请上传规范文档" /> }}
          pagination={{ pageSize: 20 }}
          size="middle"
        />
      </Card>
    </div>
  );
}
