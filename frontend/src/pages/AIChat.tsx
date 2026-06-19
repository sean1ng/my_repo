/**
 * AI Chat page — conversational interface with context switching.
 */
import { useState, useRef, useEffect } from 'react';
import {
  Card, Input, Button, Select, Space, Typography, Avatar, Divider, List, Spin, message, Tag,
} from 'antd';
import {
  RobotOutlined, UserOutlined, SendOutlined, ClearOutlined,
  BookOutlined, ToolOutlined, EyeOutlined,
} from '@ant-design/icons';
import { aiAPI, type ConversationItem, type Citation } from '../services/api';

const { Title, Text, Paragraph } = Typography;
const { TextArea } = Input;

interface ChatMsg {
  role: 'user' | 'assistant' | 'system';
  content: string;
  citations?: Citation[];
}

const contextOptions = [
  { value: 'general', label: '通用问答', icon: <RobotOutlined /> },
  { value: 'spec_query', label: '规范查询', icon: <BookOutlined /> },
  { value: 'design_advice', label: '设计建议', icon: <ToolOutlined /> },
  { value: 'drawing_review', label: '图纸审核', icon: <EyeOutlined /> },
];

export default function AIChatPage() {
  const [conversations, setConversations] = useState<ConversationItem[]>([]);
  const [activeConvoId, setActiveConvoId] = useState<string | undefined>();
  const [messages, setMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState('');
  const [contextType, setContextType] = useState('general');
  const [sending, setSending] = useState(false);
  const chatEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    loadConversations();
  }, []);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadConversations = async () => {
    try {
      const { data } = await aiAPI.listConversations();
      setConversations(data);
    } catch { /* ignore */ }
  };

  const handleSend = async () => {
    const text = input.trim();
    if (!text || sending) return;

    const userMsg: ChatMsg = { role: 'user', content: text };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setSending(true);

    try {
      const { data } = await aiAPI.chat({
        conversation_id: activeConvoId,
        message: text,
        context_type: contextType,
        stream: false,
      });

      // Store conversation_id for follow-ups
      if (data.conversation_id && !activeConvoId) {
        setActiveConvoId(data.conversation_id);
        loadConversations();
      }

      const aiMsg: ChatMsg = {
        role: 'assistant',
        content: data.content,
        citations: data.citations,
      };
      setMessages((prev) => [...prev, aiMsg]);
    } catch (err: any) {
      message.error(err.response?.data?.detail || '发送失败');
    } finally {
      setSending(false);
    }
  };

  const handleNewChat = () => {
    setActiveConvoId(undefined);
    setMessages([]);
  };

  const handleSelectConvo = async (id: string) => {
    setActiveConvoId(id);
    try {
      const { data } = await aiAPI.getConversation(id);
      setMessages(data.messages || []);
    } catch {
      message.error('加载对话失败');
    }
  };

  return (
    <div style={{ display: 'flex', gap: 16, height: 'calc(100vh - 120px)' }}>
      {/* Sidebar: conversation list */}
      <Card
        title="对话历史"
        style={{ width: 260, flexShrink: 0 }}
        bodyStyle={{ padding: 0 }}
        extra={<Button type="text" icon={<ClearOutlined />} onClick={handleNewChat}>新建</Button>}
      >
        <List
          dataSource={conversations}
          locale={{ emptyText: '暂无对话' }}
          renderItem={(item) => (
            <List.Item
              style={{
                padding: '8px 16px',
                cursor: 'pointer',
                background: item.id === activeConvoId ? '#e6f4ff' : undefined,
              }}
              onClick={() => handleSelectConvo(item.id)}
            >
              <List.Item.Meta
                title={<Text ellipsis style={{ fontSize: 13 }}>{item.title || '新对话'}</Text>}
                description={
                  <Space size={4}>
                    <Tag style={{ fontSize: 10 }}>{item.context_type}</Tag>
                    <Text type="secondary" style={{ fontSize: 11 }}>{item.message_count}条消息</Text>
                  </Space>
                }
              />
            </List.Item>
          )}
        />
      </Card>

      {/* Main chat area */}
      <Card
        title={
          <Space>
            <RobotOutlined />
            <span>AI 设计助手</span>
            <Select
              value={contextType}
              onChange={setContextType}
              size="small"
              style={{ width: 120 }}
              options={contextOptions}
            />
          </Space>
        }
        style={{ flex: 1, display: 'flex', flexDirection: 'column' }}
        bodyStyle={{ flex: 1, display: 'flex', flexDirection: 'column', padding: 0 }}
      >
        {/* Messages */}
        <div style={{ flex: 1, overflow: 'auto', padding: '16px 24px' }}>
          {messages.length === 0 && (
            <div style={{ textAlign: 'center', marginTop: 80, color: '#999' }}>
              <RobotOutlined style={{ fontSize: 48, marginBottom: 16 }} />
              <Paragraph type="secondary">
                选择对话模式，开始咨询排水设计问题。
              </Paragraph>
              <Paragraph type="secondary">
                支持：规范条文查询 / 设计参数推荐 / 图纸审核
              </Paragraph>
            </div>
          )}

          {messages.map((msg, i) => (
            <div key={i} style={{ marginBottom: 24 }}>
              <div style={{
                display: 'flex',
                gap: 12,
                flexDirection: msg.role === 'user' ? 'row-reverse' : 'row',
              }}>
                <Avatar
                  icon={msg.role === 'user' ? <UserOutlined /> : <RobotOutlined />}
                  style={{
                    backgroundColor: msg.role === 'user' ? '#1677ff' : '#52c41a',
                    flexShrink: 0,
                  }}
                />
                <div style={{
                  maxWidth: '75%',
                  padding: '12px 16px',
                  borderRadius: 12,
                  background: msg.role === 'user' ? '#e6f4ff' : '#f6ffed',
                  border: `1px solid ${msg.role === 'user' ? '#91caff' : '#b7eb8f'}`,
                }}>
                  <div style={{ whiteSpace: 'pre-wrap', lineHeight: 1.7 }}>
                    {msg.content}
                  </div>

                  {/* Citations */}
                  {msg.citations && msg.citations.length > 0 && (
                    <>
                      <Divider style={{ margin: '8px 0' }} />
                      <Text type="secondary" style={{ fontSize: 12 }}>
                        引用规范:
                      </Text>
                      {msg.citations.map((cit, j) => (
                        <Tag key={j} color={cit.is_mandatory ? 'red' : 'blue'} style={{ marginTop: 4 }}>
                          {cit.standard_code} {cit.clause_number ? `第${cit.clause_number}条` : ''}
                        </Tag>
                      ))}
                    </>
                  )}
                </div>
              </div>
            </div>
          ))}

          {sending && (
            <div style={{ display: 'flex', gap: 12, alignItems: 'center', marginBottom: 24 }}>
              <Avatar icon={<RobotOutlined />} style={{ backgroundColor: '#52c41a' }} />
              <Spin size="small" /> <Text type="secondary">AI 正在思考...</Text>
            </div>
          )}

          <div ref={chatEndRef} />
        </div>

        {/* Input area */}
        <div style={{ padding: '12px 24px', borderTop: '1px solid #f0f0f0' }}>
          <Space.Compact style={{ width: '100%' }}>
            <TextArea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onPressEnter={(e) => {
                if (!e.shiftKey) {
                  e.preventDefault();
                  handleSend();
                }
              }}
              placeholder="输入排水设计问题，按 Enter 发送，Shift+Enter 换行..."
              autoSize={{ minRows: 2, maxRows: 6 }}
              disabled={sending}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleSend}
              loading={sending}
              style={{ height: 'auto' }}
            >
              发送
            </Button>
          </Space.Compact>
        </div>
      </Card>
    </div>
  );
}
