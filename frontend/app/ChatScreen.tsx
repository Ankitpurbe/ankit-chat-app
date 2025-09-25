import React, { useState, useEffect, useCallback, useRef } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  FlatList,
  TextInput,
  KeyboardAvoidingView,
  Platform,
  Alert,
  Image,
  Modal,
  ScrollView,
  Keyboard,
} from 'react-native';
import { SafeAreaView } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import { useChatStore } from './store/chatStore';

interface Message {
  id: string;
  conversation_id: string;
  content: string;
  role: string;
  message_type: string;
  image_data?: string;
  timestamp: string;
}

interface Persona {
  id: string;
  name: string;
  description: string;
  system_message: string;
}

export default function ChatScreen({ route, navigation }: any) {
  const { conversationId, title, personaId: initialPersonaId } = route.params;
  const [messages, setMessages] = useState<Message[]>([]);
  const [inputText, setInputText] = useState('');
  const [loading, setLoading] = useState(false);
  const [showPersonaModal, setShowPersonaModal] = useState(false);
  const [currentPersonaId, setCurrentPersonaId] = useState(initialPersonaId || 'default');
  const [showImagePrompt, setShowImagePrompt] = useState(false);
  const [imagePrompt, setImagePrompt] = useState('');
  const flatListRef = useRef<FlatList>(null);
  const { personas, loadPersonas } = useChatStore();

  const loadMessages = async () => {
    try {
      const backendUrl = process.env.EXPO_PUBLIC_BACKEND_URL;
      const response = await fetch(`${backendUrl}/api/conversations/${conversationId}/messages`);
      const data = await response.json();
      setMessages(data);
    } catch (error) {
      console.error('Error loading messages:', error);
      Alert.alert('Error', 'Failed to load messages');
    }
  };

  useEffect(() => {
    loadMessages();
    loadPersonas();
  }, [conversationId]);

  useEffect(() => {
    // Auto-scroll to bottom when new messages are added
    if (messages.length > 0) {
      setTimeout(() => {
        flatListRef.current?.scrollToEnd({ animated: true });
      }, 100);
    }
  }, [messages]);

  const sendMessage = async () => {
    if (!inputText.trim() || loading) return;

    const messageText = inputText.trim();
    setInputText('');
    setLoading(true);
    Keyboard.dismiss();

    try {
      const backendUrl = process.env.EXPO_PUBLIC_BACKEND_URL;
      const response = await fetch(`${backendUrl}/api/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          content: messageText,
          conversation_id: conversationId,
          message_type: 'text'
        }),
      });

      if (response.ok) {
        await loadMessages();
      } else {
        throw new Error('Failed to send message');
      }
    } catch (error) {
      console.error('Error sending message:', error);
      Alert.alert('Error', 'Failed to send message. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const generateImage = async () => {
    if (!imagePrompt.trim() || loading) return;

    const prompt = imagePrompt.trim();
    setImagePrompt('');
    setShowImagePrompt(false);
    setLoading(true);

    try {
      const backendUrl = process.env.EXPO_PUBLIC_BACKEND_URL;
      const response = await fetch(`${backendUrl}/api/generate-image`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          prompt: prompt,
          conversation_id: conversationId
        }),
      });

      if (response.ok) {
        await loadMessages();
      } else {
        throw new Error('Failed to generate image');
      }
    } catch (error) {
      console.error('Error generating image:', error);
      Alert.alert('Error', 'Failed to generate image. Please try again.');
    } finally {
      setLoading(false);
    }
  };

  const changePersona = async (personaId: string) => {
    try {
      const backendUrl = process.env.EXPO_PUBLIC_BACKEND_URL;
      await fetch(`${backendUrl}/api/conversations/${conversationId}/persona?persona_id=${personaId}`, {
        method: 'PUT',
      });
      setCurrentPersonaId(personaId);
      setShowPersonaModal(false);
    } catch (error) {
      console.error('Error changing persona:', error);
      Alert.alert('Error', 'Failed to change persona');
    }
  };

  const getCurrentPersona = () => {
    return personas.find(p => p.id === currentPersonaId) || personas[0];
  };

  const renderMessage = ({ item }: { item: Message }) => {
    const isUser = item.role === 'user';
    
    return (
      <View style={[styles.messageContainer, isUser ? styles.userMessage : styles.assistantMessage]}>
        <View style={[styles.messageBubble, isUser ? styles.userBubble : styles.assistantBubble]}>
          {item.message_type === 'image' && item.image_data ? (
            <View>
              <Image
                source={{ uri: `data:image/jpeg;base64,${item.image_data}` }}
                style={styles.messageImage}
                resizeMode="contain"
              />
              <Text style={[styles.messageText, isUser ? styles.userText : styles.assistantText]}>
                {item.content}
              </Text>
            </View>
          ) : (
            <Text style={[styles.messageText, isUser ? styles.userText : styles.assistantText]}>
              {item.content}
            </Text>
          )}
        </View>
        <Text style={styles.messageTime}>
          {new Date(item.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
        </Text>
      </View>
    );
  };

  const renderPersonaModal = () => (
    <Modal
      visible={showPersonaModal}
      transparent
      animationType="slide"
      onRequestClose={() => setShowPersonaModal(false)}
    >
      <View style={styles.modalOverlay}>
        <View style={styles.modalContent}>
          <View style={styles.modalHeader}>
            <Text style={styles.modalTitle}>Choose AI Persona</Text>
            <TouchableOpacity onPress={() => setShowPersonaModal(false)}>
              <Ionicons name="close" size={24} color="#ffffff" />
            </TouchableOpacity>
          </View>
          <ScrollView style={styles.personaList}>
            {personas.map((persona) => (
              <TouchableOpacity
                key={persona.id}
                style={[
                  styles.personaItem,
                  currentPersonaId === persona.id && styles.selectedPersonaItem
                ]}
                onPress={() => changePersona(persona.id)}
              >
                <Text style={styles.personaName}>{persona.name}</Text>
                <Text style={styles.personaDescription}>{persona.description}</Text>
              </TouchableOpacity>
            ))}
          </ScrollView>
        </View>
      </View>
    </Modal>
  );

  const renderImagePromptModal = () => (
    <Modal
      visible={showImagePrompt}
      transparent
      animationType="slide"
      onRequestClose={() => setShowImagePrompt(false)}
    >
      <View style={styles.modalOverlay}>
        <View style={styles.modalContent}>
          <View style={styles.modalHeader}>
            <Text style={styles.modalTitle}>Generate Image</Text>
            <TouchableOpacity onPress={() => setShowImagePrompt(false)}>
              <Ionicons name="close" size={24} color="#ffffff" />
            </TouchableOpacity>
          </View>
          <Text style={styles.modalSubtitle}>
            Describe the image you want to generate:
          </Text>
          <TextInput
            style={styles.imagePromptInput}
            value={imagePrompt}
            onChangeText={setImagePrompt}
            placeholder="e.g., A beautiful sunset over mountains..."
            placeholderTextColor="#666"
            multiline
            autoFocus
          />
          <TouchableOpacity
            style={[styles.generateButton, !imagePrompt.trim() && styles.generateButtonDisabled]}
            onPress={generateImage}
            disabled={!imagePrompt.trim() || loading}
          >
            <Text style={styles.generateButtonText}>
              {loading ? 'Generating...' : 'Generate Image'}
            </Text>
          </TouchableOpacity>
        </View>
      </View>
    </Modal>
  );

  return (
    <SafeAreaView style={styles.container}>
      <View style={styles.header}>
        <TouchableOpacity onPress={() => setShowPersonaModal(true)}>
          <Text style={styles.personaButton}>{getCurrentPersona()?.name || 'Ankit Assistant'}</Text>
        </TouchableOpacity>
        <TouchableOpacity onPress={() => setShowImagePrompt(true)}>
          <Ionicons name="image-outline" size={24} color="#007AFF" />
        </TouchableOpacity>
      </View>

      <KeyboardAvoidingView 
        style={styles.chatContainer}
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        <FlatList
          ref={flatListRef}
          data={messages}
          renderItem={renderMessage}
          keyExtractor={(item) => item.id}
          style={styles.messagesList}
          contentContainerStyle={styles.messagesContent}
          onContentSizeChange={() => flatListRef.current?.scrollToEnd({ animated: true })}
        />

        <View style={styles.inputContainer}>
          <TextInput
            style={styles.textInput}
            value={inputText}
            onChangeText={setInputText}
            placeholder="Type a message..."
            placeholderTextColor="#666"
            multiline
            maxLength={2000}
            editable={!loading}
          />
          <TouchableOpacity
            style={[styles.sendButton, (!inputText.trim() || loading) && styles.sendButtonDisabled]}
            onPress={sendMessage}
            disabled={!inputText.trim() || loading}
          >
            {loading ? (
              <Ionicons name="ellipsis-horizontal" size={20} color="#ffffff" />
            ) : (
              <Ionicons name="send" size={20} color="#ffffff" />
            )}
          </TouchableOpacity>
        </View>
      </KeyboardAvoidingView>

      {renderPersonaModal()}
      {renderImagePromptModal()}
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#0c0c0c',
  },
  header: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingHorizontal: 16,
    paddingVertical: 12,
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  personaButton: {
    color: '#007AFF',
    fontSize: 16,
    fontWeight: '600',
  },
  chatContainer: {
    flex: 1,
  },
  messagesList: {
    flex: 1,
  },
  messagesContent: {
    paddingVertical: 16,
  },
  messageContainer: {
    paddingHorizontal: 16,
    marginVertical: 4,
  },
  userMessage: {
    alignItems: 'flex-end',
  },
  assistantMessage: {
    alignItems: 'flex-start',
  },
  messageBubble: {
    maxWidth: '80%',
    borderRadius: 18,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  userBubble: {
    backgroundColor: '#007AFF',
  },
  assistantBubble: {
    backgroundColor: '#1a1a1a',
  },
  messageText: {
    fontSize: 16,
    lineHeight: 20,
  },
  userText: {
    color: '#ffffff',
  },
  assistantText: {
    color: '#ffffff',
  },
  messageImage: {
    width: 200,
    height: 200,
    borderRadius: 12,
    marginBottom: 8,
  },
  messageTime: {
    fontSize: 12,
    color: '#666',
    marginTop: 4,
  },
  inputContainer: {
    flexDirection: 'row',
    paddingHorizontal: 16,
    paddingVertical: 16,
    paddingBottom: Platform.OS === 'ios' ? 34 : 16,
    backgroundColor: '#0c0c0c',
    borderTopWidth: 1,
    borderTopColor: '#333',
    alignItems: 'flex-end',
  },
  textInput: {
    flex: 1,
    backgroundColor: '#1a1a1a',
    borderRadius: 20,
    paddingHorizontal: 16,
    paddingVertical: 12,
    color: '#ffffff',
    fontSize: 16,
    maxHeight: 100,
    marginRight: 12,
  },
  sendButton: {
    backgroundColor: '#007AFF',
    borderRadius: 20,
    width: 40,
    height: 40,
    justifyContent: 'center',
    alignItems: 'center',
  },
  sendButtonDisabled: {
    backgroundColor: '#333',
  },
  modalOverlay: {
    flex: 1,
    backgroundColor: 'rgba(0, 0, 0, 0.5)',
    justifyContent: 'flex-end',
  },
  modalContent: {
    backgroundColor: '#1a1a1a',
    borderTopLeftRadius: 20,
    borderTopRightRadius: 20,
    maxHeight: '70%',
  },
  modalHeader: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    padding: 20,
    borderBottomWidth: 1,
    borderBottomColor: '#333',
  },
  modalTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#ffffff',
  },
  modalSubtitle: {
    fontSize: 16,
    color: '#999',
    padding: 20,
    paddingBottom: 12,
  },
  personaList: {
    paddingHorizontal: 20,
  },
  personaItem: {
    paddingVertical: 16,
    paddingHorizontal: 16,
    borderRadius: 12,
    marginVertical: 4,
    backgroundColor: '#0c0c0c',
  },
  selectedPersonaItem: {
    backgroundColor: '#007AFF20',
    borderWidth: 1,
    borderColor: '#007AFF',
  },
  personaName: {
    fontSize: 16,
    fontWeight: '600',
    color: '#ffffff',
  },
  personaDescription: {
    fontSize: 14,
    color: '#999',
    marginTop: 4,
  },
  imagePromptInput: {
    backgroundColor: '#0c0c0c',
    borderRadius: 12,
    padding: 16,
    color: '#ffffff',
    fontSize: 16,
    minHeight: 80,
    marginHorizontal: 20,
    textAlignVertical: 'top',
  },
  generateButton: {
    backgroundColor: '#007AFF',
    borderRadius: 12,
    padding: 16,
    margin: 20,
    alignItems: 'center',
  },
  generateButtonDisabled: {
    backgroundColor: '#333',
  },
  generateButtonText: {
    color: '#ffffff',
    fontSize: 16,
    fontWeight: '600',
  },
});