import React, { useState, useEffect, useRef } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Bot, User, Download, MessageCircle, FolderPlus, FileText, Zap, Copy, CheckCircle, AlertCircle } from 'lucide-react';
import { AnimatedBackground } from '../ui/AnimatedBackground.jsx';

export const BotInteractionSection = () => {
    const [messages, setMessages] = useState([
        { 
            id: 1, 
            sender: 'bot', 
            text: 'Hello! I\'m BillBot 🤖, your AI assistant for invoice processing. I can help you:', 
            timestamp: new Date(),
            status: 'delivered'
        }
    ]);
    const [inputValue, setInputValue] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [sessionId, setSessionId] = useState(null);
    const [messageIdCounter, setMessageIdCounter] = useState(3);
    const messagesEndRef = useRef(null);
    const inputRef = useRef(null);

    const filePathRegex = /'([^']+Processed[\\/][^']+\.xlsx)'/;
    const driveUrlRegex = /https:\/\/drive\.google\.com\/drive\/folders\/[\w-]+/g;

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(scrollToBottom, [messages]);

    const quickActions = [
        { icon: FolderPlus, text: 'Create folder for my invoices', color: 'from-blue-500 to-blue-600' },
        { icon: FileText, text: 'Process invoices from folder', color: 'from-green-500 to-green-600' },
        { icon: MessageCircle, text: 'Help me get started', color: 'from-purple-500 to-purple-600' }
    ];

    const handleQuickAction = (text) => {
        setInputValue(text);
        inputRef.current?.focus();
    };

    const copyToClipboard = async (text) => {
        try {
            await navigator.clipboard.writeText(text);
            // Could add a toast notification here
        } catch (err) {
            console.error('Failed to copy text: ', err);
        }
    };

    const handleSendMessage = async (e) => {
        e.preventDefault();
        if (!inputValue.trim() || isLoading) return;

        const newMessageId = messageIdCounter;
        setMessageIdCounter(prev => prev + 1);
        
        const userMessage = { 
            id: newMessageId, 
            sender: 'user', 
            text: inputValue, 
            timestamp: new Date(),
            status: 'sending'
        };
        
        setMessages(prev => [...prev, userMessage]);
        const currentInput = inputValue;
        setInputValue('');
        setIsLoading(true);

        // Update message status to sent
        setTimeout(() => {
            setMessages(prev => prev.map(msg => 
                msg.id === newMessageId ? { ...msg, status: 'sent' } : msg
            ));
        }, 500);

        try {
            const response = await fetch(`${import.meta.env.VITE_API_BASE_URL}/api/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ message: currentInput, session_id: sessionId }),
            });
            
            if (!response.ok) {
                throw new Error(`HTTP error! status: ${response.status}`);
            }
            
            const data = await response.json();
            
            const botMessage = { 
                id: messageIdCounter + 1, 
                sender: 'bot', 
                text: data.response, 
                timestamp: new Date(),
                status: 'delivered'
            };
            
            setMessages(prev => prev.map(msg => 
                msg.id === newMessageId ? { ...msg, status: 'delivered' } : msg
            ));
            
            setMessages(prev => [...prev, botMessage]);
            setMessageIdCounter(prev => prev + 2);
            
            if (!sessionId) setSessionId(data.session_id);
            
        } catch (error) {
            console.error('Chat error:', error);
            
            // Update user message status to error
            setMessages(prev => prev.map(msg => 
                msg.id === newMessageId ? { ...msg, status: 'error' } : msg
            ));
            
            const errorMessage = { 
                id: messageIdCounter + 1,
                sender: 'bot', 
                text: 'Sorry, I\'m having trouble connecting right now. Please check if the backend server is running and try again. 🔧', 
                timestamp: new Date(),
                status: 'delivered',
                isError: true
            };
            setMessages(prev => [...prev, errorMessage]);
            setMessageIdCounter(prev => prev + 2);
        } finally {
            setIsLoading(false);
        }
    };

    const getStatusIcon = (status) => {
        switch (status) {
            case 'sending': return <div className="w-2 h-2 bg-gray-400 rounded-full animate-pulse" />;
            case 'sent': return <div className="w-2 h-2 bg-blue-400 rounded-full" />;
            case 'delivered': return <CheckCircle className="w-3 h-3 text-green-400" />;
            case 'error': return <AlertCircle className="w-3 h-3 text-red-400" />;
            default: return null;
        }
    };

    return (
        <AnimatedBackground variant="gradient">
            <section id="bot-section" className="py-12 min-h-screen flex flex-col justify-center">
                <div className="max-w-5xl mx-auto px-4 w-full">
                    <motion.div 
                        initial={{ opacity: 0, y: 30 }}
                        whileInView={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.8 }}
                        viewport={{ once: true }}
                        className="bg-slate-900/80 backdrop-blur-2xl border border-slate-700/30 rounded-3xl shadow-2xl h-[85vh] flex flex-col overflow-hidden"
                    >
                        {/* Header */}
                        <div className="p-6 border-b border-slate-700/50 bg-gradient-to-r from-blue-600/10 to-purple-600/10">
                            <div className="flex items-center justify-between">
                                <div className="flex items-center gap-3">
                                    <div className="relative">
                                        <div className="bg-gradient-to-br from-blue-500 to-purple-600 p-2.5 rounded-2xl">
                                            <Bot className="w-8 h-8 text-white" />
                                        </div>
                                        <motion.div 
                                            className="absolute -bottom-1 -right-1 w-4 h-4 bg-green-400 rounded-full border-2 border-slate-900"
                                            animate={{ scale: [1, 1.1, 1] }}
                                            transition={{ duration: 2, repeat: Infinity }}
                                        />
                                    </div>
                                    <div>
                                        <h2 className="text-2xl font-bold bg-gradient-to-r from-white to-slate-300 bg-clip-text text-transparent">
                                            BillBot AI Assistant
                                        </h2>
                                        <p className="text-sm text-slate-400">Online • Ready to help</p>
                                    </div>
                                </div>
                                <div className="flex items-center gap-2 text-xs text-slate-400">
                                    <Zap className="w-4 h-4" />
                                    <span>Powered by AI</span>
                                </div>
                            </div>
                        </div>
                        
                        {/* Messages Area */}
                        <div className="flex-1 overflow-y-auto p-6 space-y-4 bg-gradient-to-b from-slate-900/30 to-slate-900/60">
                            <AnimatePresence mode="popLayout">
                                {messages.map((msg) => {
                                    const fileMatch = msg.text.match(filePathRegex);
                                    const filePath = fileMatch ? fileMatch[1].replace(/\\/g, '/') : null;
                                    const driveUrls = msg.text.match(driveUrlRegex);

                                    return (
                                        <motion.div
                                            key={msg.id}
                                            layout
                                            initial={{ opacity: 0, y: 20, scale: 0.95 }}
                                            animate={{ opacity: 1, y: 0, scale: 1 }}
                                            exit={{ opacity: 0, y: -20, scale: 0.95 }}
                                            transition={{ duration: 0.3, type: "spring", stiffness: 100 }}
                                            className={`flex gap-4 ${msg.sender === 'user' ? 'justify-end' : 'justify-start'}`}
                                        >
                                            {msg.sender === 'bot' && (
                                                <div className="flex-shrink-0">
                                                    <div className="bg-gradient-to-br from-blue-500 to-purple-600 p-2 rounded-2xl shadow-lg">
                                                        <Bot className="w-6 h-6 text-white" />
                                                    </div>
                                                </div>
                                            )}
                                            
                                            <div className={`group max-w-2xl ${msg.sender === 'user' ? 'order-first' : ''}`}>
                                                <div className={`relative p-4 rounded-2xl shadow-lg transition-all duration-200 group-hover:shadow-xl ${
                                                    msg.sender === 'user' 
                                                        ? 'bg-gradient-to-br from-blue-600 to-purple-600 text-white' 
                                                        : msg.isError 
                                                        ? 'bg-red-900/20 border border-red-500/30 text-red-100'
                                                        : 'bg-slate-800/60 backdrop-blur-sm border border-slate-700/30 text-slate-100'
                                                }`}>
                                                    <div className="flex items-start justify-between gap-3">
                                                        <p className="whitespace-pre-wrap text-sm leading-relaxed flex-1">{msg.text}</p>
                                                        <button 
                                                            onClick={() => copyToClipboard(msg.text)}
                                                            className="opacity-0 group-hover:opacity-100 transition-opacity p-1 hover:bg-white/10 rounded"
                                                            title="Copy message"
                                                        >
                                                            <Copy className="w-3 h-3" />
                                                        </button>
                                                    </div>
                                                    
                                                    {/* Drive URLs */}
                                                    {driveUrls && (
                                                        <div className="mt-3 space-y-2">
                                                            {driveUrls.map((url, idx) => (
                                                                <a 
                                                                    key={idx}
                                                                    href={url}
                                                                    target="_blank"
                                                                    rel="noopener noreferrer"
                                                                    className="inline-flex items-center gap-2 bg-blue-600/20 hover:bg-blue-600/30 backdrop-blur-sm text-blue-300 font-medium py-2 px-3 rounded-lg transition-all duration-200 text-sm border border-blue-500/30"
                                                                >
                                                                    <FolderPlus className="w-4 h-4" />
                                                                    Open Google Drive Folder
                                                                </a>
                                                            ))}
                                                        </div>
                                                    )}
                                                    
                                                    {/* Download Button */}
                                                    {filePath && (
                                                        <motion.a 
                                                            initial={{ scale: 0 }}
                                                            animate={{ scale: 1 }}
                                                            href={`${import.meta.env.VITE_API_BASE_URL}/api/download?path=${encodeURIComponent(filePath)}`}
                                                            target="_blank"
                                                            rel="noopener noreferrer"
                                                            className="mt-3 inline-flex items-center gap-2 bg-green-600 hover:bg-green-500 text-white font-semibold py-2.5 px-4 rounded-xl transition-all duration-200 shadow-lg hover:shadow-xl"
                                                        >
                                                            <Download className="w-4 h-4" />
                                                            Download Excel Report
                                                        </motion.a>
                                                    )}
                                                    
                                                    {/* Timestamp and Status */}
                                                    <div className={`flex items-center justify-between mt-2 text-xs opacity-60 ${
                                                        msg.sender === 'user' ? 'text-blue-100' : 'text-slate-400'
                                                    }`}>
                                                        <span>{msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                                                        {msg.sender === 'user' && (
                                                            <div className="flex items-center gap-1">
                                                                {getStatusIcon(msg.status)}
                                                            </div>
                                                        )}
                                                    </div>
                                                </div>
                                            </div>
                                            
                                            {msg.sender === 'user' && (
                                                <div className="flex-shrink-0">
                                                    <div className="bg-gradient-to-br from-purple-600 to-pink-600 p-2 rounded-2xl shadow-lg">
                                                        <User className="w-6 h-6 text-white" />
                                                    </div>
                                                </div>
                                            )}
                                        </motion.div>
                                    );
                                })}
                            </AnimatePresence>
                            
                            {/* Typing Indicator */}
                            <AnimatePresence>
                                {isLoading && (
                                    <motion.div 
                                        initial={{ opacity: 0, y: 20 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        exit={{ opacity: 0, y: -20 }}
                                        className="flex gap-4 justify-start"
                                    >
                                        <div className="flex-shrink-0">
                                            <div className="bg-gradient-to-br from-blue-500 to-purple-600 p-2 rounded-2xl">
                                                <Bot className="w-6 h-6 text-white" />
                                            </div>
                                        </div>
                                        <div className="bg-slate-800/60 backdrop-blur-sm border border-slate-700/30 p-4 rounded-2xl">
                                            <div className="flex items-center space-x-2">
                                                <span className="text-sm text-slate-300">BillBot is thinking</span>
                                                <div className="flex space-x-1">
                                                    {[0, 1, 2].map((i) => (
                                                        <motion.div 
                                                            key={i}
                                                            className="w-2 h-2 bg-blue-400 rounded-full" 
                                                            animate={{ 
                                                                scale: [1, 1.3, 1], 
                                                                opacity: [0.5, 1, 0.5] 
                                                            }} 
                                                            transition={{ 
                                                                duration: 1, 
                                                                repeat: Infinity, 
                                                                delay: i * 0.2 
                                                            }} 
                                                        />
                                                    ))}
                                                </div>
                                            </div>
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>
                            
                            <div ref={messagesEndRef} />
                        </div>

                        {/* Quick Actions */}
                        {messages.length <= 2 && (
                            <motion.div 
                                initial={{ opacity: 0, y: 20 }}
                                animate={{ opacity: 1, y: 0 }}
                                transition={{ delay: 1 }}
                                className="px-6 py-3 border-t border-slate-700/30"
                            >
                                <div className="flex flex-wrap gap-2">
                                    <span className="text-xs text-slate-400 mr-2 self-center">Quick actions:</span>
                                    {quickActions.map((action, idx) => {
                                        const Icon = action.icon;
                                        return (
                                            <motion.button
                                                key={idx}
                                                whileHover={{ scale: 1.02 }}
                                                whileTap={{ scale: 0.98 }}
                                                onClick={() => handleQuickAction(action.text)}
                                                className={`inline-flex items-center gap-2 px-3 py-1.5 bg-gradient-to-r ${action.color} text-white text-xs rounded-full hover:shadow-lg transition-all duration-200`}
                                            >
                                                <Icon className="w-3 h-3" />
                                                {action.text}
                                            </motion.button>
                                        );
                                    })}
                                </div>
                            </motion.div>
                        )}

                        {/* Input Area */}
                        <div className="p-6 border-t border-slate-700/30 bg-slate-900/40">
                            <form onSubmit={handleSendMessage} className="flex items-end gap-3">
                                <div className="flex-1 relative">
                                    <textarea
                                        ref={inputRef}
                                        value={inputValue}
                                        onChange={(e) => setInputValue(e.target.value)}
                                        onKeyDown={(e) => {
                                            if (e.key === 'Enter' && !e.shiftKey) {
                                                e.preventDefault();
                                                handleSendMessage(e);
                                            }
                                        }}
                                        placeholder="Type your message here... (Press Enter to send, Shift+Enter for new line)"
                                        className="w-full px-4 py-3 pr-12 bg-slate-800/60 backdrop-blur-sm border border-slate-600/50 rounded-2xl text-white placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-500/50 focus:border-blue-500/50 resize-none min-h-[48px] max-h-32 transition-all duration-200"
                                        disabled={isLoading}
                                        rows={1}
                                        style={{ 
                                            height: 'auto',
                                            minHeight: '48px'
                                        }}
                                    />
                                    <div className="absolute right-3 bottom-3 text-xs text-slate-500">
                                        {inputValue.length > 0 && `${inputValue.length}`}
                                    </div>
                                </div>
                                <motion.button
                                    type="submit"
                                    disabled={isLoading || !inputValue.trim()}
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                    className="bg-gradient-to-r from-blue-600 to-purple-600 hover:from-blue-500 hover:to-purple-500 text-white font-bold p-3 rounded-2xl transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed shadow-lg hover:shadow-xl"
                                >
                                    {isLoading ? (
                                        <motion.div 
                                            animate={{ rotate: 360 }}
                                            transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                                            className="w-6 h-6 border-2 border-white/30 border-t-white rounded-full"
                                        />
                                    ) : (
                                        <Send className="w-6 h-6" />
                                    )}
                                </motion.button>
                            </form>
                        </div>
                    </motion.div>
                </div>
            </section>
        </AnimatedBackground>
    );
};

// Auto-resize textarea
const useAutoResizeTextarea = (textareaRef, value) => {
    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = `${textareaRef.current.scrollHeight}px`;
        }
    }, [value]);
};

// Add this hook to the component if you want auto-resizing textarea
// useAutoResizeTextarea(inputRef, inputValue);
