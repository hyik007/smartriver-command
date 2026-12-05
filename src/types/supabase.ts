export type Json =
  | string
  | number
  | boolean
  | null
  | { [key: string]: Json | undefined }
  | Json[]

export type Database = {
  // Allows to automatically instantiate createClient with right options
  // instead of createClient<Database, { PostgrestVersion: 'XX' }>(URL, KEY)
  __InternalSupabase: {
    PostgrestVersion: "17.1"
  }
  public: {
    Tables: {
      audit_ledger: {
        Row: {
          actor_id: string
          created_at: string
          entry_hash: string
          event_type: string
          payload: NonNullable<Json>
          prev_hash: string
          seq: number
          target_id: string | null
        }
        ComputedFields: never
        Insert: {
          actor_id: string
          created_at?: string
          entry_hash: string
          event_type: string
          payload?: NonNullable<Json>
          prev_hash: string
          seq?: never
          target_id?: string | null
        }
        Update: {
          actor_id?: string
          created_at?: string
          entry_hash?: string
          event_type?: string
          payload?: NonNullable<Json>
          prev_hash?: string
          seq?: never
          target_id?: string | null
        }
        Relationships: []
      }
      daily_rondas: {
        Row: {
          created_at: string
          done: boolean
          done_at: string | null
          gps_distance_m: number | null
          id: number
          operator_id: string
          proof_img: string | null
          ronda_code: string
          scheduled_time: string
          shift_date: string
          title: string
        }
        ComputedFields: never
        Insert: {
          created_at?: string
          done?: boolean
          done_at?: string | null
          gps_distance_m?: number | null
          id?: never
          operator_id: string
          proof_img?: string | null
          ronda_code: string
          scheduled_time: string
          shift_date?: string
          title: string
        }
        Update: {
          created_at?: string
          done?: boolean
          done_at?: string | null
          gps_distance_m?: number | null
          id?: never
          operator_id?: string
          proof_img?: string | null
          ronda_code?: string
          scheduled_time?: string
          shift_date?: string
          title?: string
        }
        Relationships: [
          {
            foreignKeyName: "daily_rondas_operator_id_fkey"
            columns: ["operator_id"]
            isOneToOne: false
            referencedRelation: "operators"
            referencedColumns: ["operator_id"]
          },
        ]
      }
      inventory_items: {
        Row: {
          category: string
          critical: boolean
          image_url: string | null
          name: string
          par_per_toolbox: number
          sku: string
          updated_at: string
          warehouse_qty: number
        }
        ComputedFields: never
        Insert: {
          category: string
          critical?: boolean
          image_url?: string | null
          name: string
          par_per_toolbox?: number
          sku: string
          updated_at?: string
          warehouse_qty?: number
        }
        Update: {
          category?: string
          critical?: boolean
          image_url?: string | null
          name?: string
          par_per_toolbox?: number
          sku?: string
          updated_at?: string
          warehouse_qty?: number
        }
        Relationships: []
      }
      operators: {
        Row: {
          auth_user_id: string | null
          created_at: string
          display_name: string
          gps_lat: number | null
          gps_lon: number | null
          last_seen_at: string | null
          merit_points: number
          operator_id: string
          rank_title: string
          role: string
          streak_days: number
          trust_score: number
        }
        ComputedFields: never
        Insert: {
          auth_user_id?: string | null
          created_at?: string
          display_name: string
          gps_lat?: number | null
          gps_lon?: number | null
          last_seen_at?: string | null
          merit_points?: number
          operator_id: string
          rank_title?: string
          role: string
          streak_days?: number
          trust_score?: number
        }
        Update: {
          auth_user_id?: string | null
          created_at?: string
          display_name?: string
          gps_lat?: number | null
          gps_lon?: number | null
          last_seen_at?: string | null
          merit_points?: number
          operator_id?: string
          rank_title?: string
          role?: string
          streak_days?: number
          trust_score?: number
        }
        Relationships: []
      }
      station_telemetry: {
        Row: {
          dust_ug: number | null
          esp32_state: string
          gas_ppm: number | null
          humidity_pct: number | null
          id: number
          node_id: string
          payload: NonNullable<Json>
          recorded_at: string
          risk_score: number | null
          status: string
          temperature_c: number | null
        }
        ComputedFields: never
        Insert: {
          dust_ug?: number | null
          esp32_state?: string
          gas_ppm?: number | null
          humidity_pct?: number | null
          id?: never
          node_id?: string
          payload?: NonNullable<Json>
          recorded_at?: string
          risk_score?: number | null
          status?: string
          temperature_c?: number | null
        }
        Update: {
          dust_ug?: number | null
          esp32_state?: string
          gas_ppm?: number | null
          humidity_pct?: number | null
          id?: never
          node_id?: string
          payload?: NonNullable<Json>
          recorded_at?: string
          risk_score?: number | null
          status?: string
          temperature_c?: number | null
        }
        Relationships: []
      }
      work_orders: {
        Row: {
          assigned_to: string | null
          completed_at: string | null
          created_at: string
          node_id: string
          parts_used: string | null
          problem: string | null
          proof_imgs: NonNullable<Json>
          root_cause: string | null
          severity: string
          sla_due_at: string | null
          sop_steps: NonNullable<Json>
          status: string
          task_id: string
          telemetry_snapshot: NonNullable<Json>
          title: string
          trigger_cctv_img: string | null
          updated_at: string
          verified_at: string | null
          verified_by: string | null
          worker_note: string | null
        }
        ComputedFields: never
        Insert: {
          assigned_to?: string | null
          completed_at?: string | null
          created_at?: string
          node_id?: string
          parts_used?: string | null
          problem?: string | null
          proof_imgs?: NonNullable<Json>
          root_cause?: string | null
          severity?: string
          sla_due_at?: string | null
          sop_steps?: NonNullable<Json>
          status?: string
          task_id: string
          telemetry_snapshot?: NonNullable<Json>
          title: string
          trigger_cctv_img?: string | null
          updated_at?: string
          verified_at?: string | null
          verified_by?: string | null
          worker_note?: string | null
        }
        Update: {
          assigned_to?: string | null
          completed_at?: string | null
          created_at?: string
          node_id?: string
          parts_used?: string | null
          problem?: string | null
          proof_imgs?: NonNullable<Json>
          root_cause?: string | null
          severity?: string
          sla_due_at?: string | null
          sop_steps?: NonNullable<Json>
          status?: string
          task_id?: string
          telemetry_snapshot?: NonNullable<Json>
          title?: string
          trigger_cctv_img?: string | null
          updated_at?: string
          verified_at?: string | null
          verified_by?: string | null
          worker_note?: string | null
        }
        Relationships: [
          {
            foreignKeyName: "work_orders_assigned_to_fkey"
            columns: ["assigned_to"]
            isOneToOne: false
            referencedRelation: "operators"
            referencedColumns: ["operator_id"]
          },
          {
            foreignKeyName: "work_orders_verified_by_fkey"
            columns: ["verified_by"]
            isOneToOne: false
            referencedRelation: "operators"
            referencedColumns: ["operator_id"]
          },
        ]
      }
      worker_toolbox_items: {
        Row: {
          id: number
          last_refill_proof: string | null
          operator_id: string
          par_qty: number
          qty: number
          sku: string
          updated_at: string
          zone: string
        }
        ComputedFields: never
        Insert: {
          id?: never
          last_refill_proof?: string | null
          operator_id: string
          par_qty?: number
          qty?: number
          sku: string
          updated_at?: string
          zone?: string
        }
        Update: {
          id?: never
          last_refill_proof?: string | null
          operator_id?: string
          par_qty?: number
          qty?: number
          sku?: string
          updated_at?: string
          zone?: string
        }
        Relationships: [
          {
            foreignKeyName: "worker_toolbox_items_operator_id_fkey"
            columns: ["operator_id"]
            isOneToOne: false
            referencedRelation: "operators"
            referencedColumns: ["operator_id"]
          },
          {
            foreignKeyName: "worker_toolbox_items_sku_fkey"
            columns: ["sku"]
            isOneToOne: false
            referencedRelation: "inventory_items"
            referencedColumns: ["sku"]
          },
        ]
      }
    }
    Views: {
      [_ in never]: never
    }
    Functions: {
      [_ in never]: never
    }
    Enums: {
      [_ in never]: never
    }
    CompositeTypes: {
      [_ in never]: never
    }
  }
}

type DatabaseWithoutInternals = Omit<Database, "__InternalSupabase">

type DefaultSchema = DatabaseWithoutInternals[Extract<keyof Database, "public">]

export type Tables<
  DefaultSchemaTableNameOrOptions extends
    | keyof (DefaultSchema["Tables"] & DefaultSchema["Views"])
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
        DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? (DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"] &
      DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Views"])[TableName] extends {
      Row: infer R
    }
    ? R
    : never
  : DefaultSchemaTableNameOrOptions extends keyof (DefaultSchema["Tables"] &
        DefaultSchema["Views"])
    ? (DefaultSchema["Tables"] &
        DefaultSchema["Views"])[DefaultSchemaTableNameOrOptions] extends {
        Row: infer R
      }
      ? R
      : never
    : never

export type TablesInsert<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Insert: infer I
    }
    ? I
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Insert: infer I
      }
      ? I
      : never
    : never

export type TablesUpdate<
  DefaultSchemaTableNameOrOptions extends
    | keyof DefaultSchema["Tables"]
    | { schema: keyof DatabaseWithoutInternals },
  TableName extends (DefaultSchemaTableNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"]
    : never) = never,
> = DefaultSchemaTableNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaTableNameOrOptions["schema"]]["Tables"][TableName] extends {
      Update: infer U
    }
    ? U
    : never
  : DefaultSchemaTableNameOrOptions extends keyof DefaultSchema["Tables"]
    ? DefaultSchema["Tables"][DefaultSchemaTableNameOrOptions] extends {
        Update: infer U
      }
      ? U
      : never
    : never

export type Enums<
  DefaultSchemaEnumNameOrOptions extends
    | keyof DefaultSchema["Enums"]
    | { schema: keyof DatabaseWithoutInternals },
  EnumName extends (DefaultSchemaEnumNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"]
    : never) = never,
> = DefaultSchemaEnumNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[DefaultSchemaEnumNameOrOptions["schema"]]["Enums"][EnumName]
  : DefaultSchemaEnumNameOrOptions extends keyof DefaultSchema["Enums"]
    ? DefaultSchema["Enums"][DefaultSchemaEnumNameOrOptions]
    : never

export type CompositeTypes<
  PublicCompositeTypeNameOrOptions extends
    | keyof DefaultSchema["CompositeTypes"]
    | { schema: keyof DatabaseWithoutInternals },
  CompositeTypeName extends (PublicCompositeTypeNameOrOptions extends {
    schema: keyof DatabaseWithoutInternals
  }
    ? keyof DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"]
    : never) = never,
> = PublicCompositeTypeNameOrOptions extends {
  schema: keyof DatabaseWithoutInternals
}
  ? DatabaseWithoutInternals[PublicCompositeTypeNameOrOptions["schema"]]["CompositeTypes"][CompositeTypeName]
  : PublicCompositeTypeNameOrOptions extends keyof DefaultSchema["CompositeTypes"]
    ? DefaultSchema["CompositeTypes"][PublicCompositeTypeNameOrOptions]
    : never

export const Constants = {
  public: {
    Enums: {},
  },
} as const

