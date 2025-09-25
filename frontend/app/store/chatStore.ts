import { create } from 'zustand';

interface Persona {
  id: string;
  name: string;
  description: string;
  system_message: string;
  avatar?: string;
}

interface ChatState {
  personas: Persona[];
  loadPersonas: () => Promise<void>;
}

export const useChatStore = create<ChatState>((set) => ({
  personas: [
    {
      id: 'default',
      name: 'Ankit Assistant',
      description: 'A helpful, creative, and friendly AI assistant',
      system_message: 'You are Ankit, a helpful, creative, and friendly AI assistant. Respond in a conversational and engaging manner.',
    },
  ],
  
  loadPersonas: async () => {
    try {
      const backendUrl = process.env.EXPO_PUBLIC_BACKEND_URL;
      const response = await fetch(`${backendUrl}/api/personas`);
      if (response.ok) {
        const personas = await response.json();
        set({ personas });
      }
    } catch (error) {
      console.error('Error loading personas:', error);
    }
  },
}));