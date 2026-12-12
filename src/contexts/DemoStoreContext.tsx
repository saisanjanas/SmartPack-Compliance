import React, { createContext, useCallback, useContext, useState } from 'react';
import {
  DEMO_AUDIT_LOGS,
  DEMO_INSPECTIONS,
  DEMO_NOTIFICATIONS,
  DEMO_PRODUCTS,
  DEMO_RULES,
  DEMO_USERS,
} from '../mocks/demoData';
import type {
  AccountStatus,
  AuditLogEntry,
  InspectionRecord,
  NotificationItem,
  Product,
  RegulatoryRule,
  User,
  UserRole,
} from '../types';

interface DemoStoreContextValue {
  products: Product[];
  inspections: InspectionRecord[];
  rules: RegulatoryRule[];
  users: User[];
  notifications: NotificationItem[];
  auditLogs: AuditLogEntry[];
  addProduct: (product: Omit<Product, 'id' | 'created_at' | 'compliance_status'>) => Product;
  updateProduct: (id: string, patch: Partial<Product>) => void;
  deleteProduct: (id: string) => void;
  addInspection: (inspection: InspectionRecord) => void;
  requestInspectionForProduct: (productId: string, requesterName: string) => void;
  updateRule: (id: string, patch: Partial<RegulatoryRule>) => void;
  updateUserStatus: (id: string, status: AccountStatus) => void;
  updateUserRole: (id: string, role: UserRole) => void;
  markNotificationRead: (id: string) => void;
  markAllNotificationsRead: () => void;
}

const DemoStoreContext = createContext<DemoStoreContextValue | null>(null);

export const DemoStoreProvider: React.FC<{ children: React.ReactNode }> = ({
  children,
}) => {
  const [products, setProducts] = useState<Product[]>(DEMO_PRODUCTS);
  const [inspections, setInspections] = useState<InspectionRecord[]>(DEMO_INSPECTIONS);
  const [rules, setRules] = useState<RegulatoryRule[]>(DEMO_RULES);
  const [users, setUsers] = useState<User[]>(DEMO_USERS);
  const [notifications, setNotifications] =
    useState<NotificationItem[]>(DEMO_NOTIFICATIONS);
  const [auditLogs, setAuditLogs] = useState<AuditLogEntry[]>(DEMO_AUDIT_LOGS);

  const appendAudit = useCallback(
    (entry: Omit<AuditLogEntry, 'id' | 'timestamp' | 'source'>) => {
      setAuditLogs((prev) => [
        {
          ...entry,
          id: `AUD-${905 + prev.length}`,
          timestamp: new Date().toISOString(),
          source: 'demo_simulation',
        },
        ...prev,
      ]);
    },
    []
  );

  const addProduct = useCallback(
    (input: Omit<Product, 'id' | 'created_at' | 'compliance_status'>): Product => {
      const created: Product = {
        ...input,
        id: `PRD-${1007 + products.length}`,
        compliance_status: 'pending',
        created_at: new Date().toISOString(),
      };
      setProducts((prev) => [created, ...prev]);
      appendAudit({
        activity: 'Added Demo Inventory Item',
        user_name: input.shopkeeper_name || 'Shopkeeper (Demo)',
        user_role: 'shopkeeper',
        related_entity: 'Product',
        entity_id: created.id,
        action_details: `Added ${created.name} (Batch ${created.batch_number}).`,
      });
      return created;
    },
    [products.length, appendAudit]
  );

  const updateProduct = useCallback((id: string, patch: Partial<Product>) => {
    setProducts((prev) =>
      prev.map((p) =>
        p.id === id ? { ...p, ...patch, updated_at: new Date().toISOString() } : p
      )
    );
  }, []);

  const deleteProduct = useCallback((id: string) => {
    setProducts((prev) => prev.filter((p) => p.id !== id));
  }, []);

  const addInspection = useCallback(
    (inspection: InspectionRecord) => {
      setInspections((prev) => [inspection, ...prev]);
      if (inspection.product_id) {
        setProducts((prev) =>
          prev.map((p) =>
            p.id === inspection.product_id
              ? {
                  ...p,
                  compliance_status: inspection.status,
                  last_inspection_id: inspection.id,
                  last_inspected_at: inspection.inspected_at,
                }
              : p
          )
        );
      }
      appendAudit({
        activity: 'Ran Demo Label Inspection',
        user_name: inspection.officer_name,
        user_role: 'officer',
        related_entity: 'Inspection',
        entity_id: inspection.id,
        action_details: `Evaluated ${inspection.product_name} -> ${inspection.status}.`,
      });
    },
    [appendAudit]
  );

  const requestInspectionForProduct = useCallback(
    (productId: string, requesterName: string) => {
      setProducts((prev) =>
        prev.map((p) =>
          p.id === productId ? { ...p, compliance_status: 'pending' } : p
        )
      );
      setNotifications((prev) => [
        {
          id: `notif-${Date.now()}`,
          title: 'Inspection Requested (Demo)',
          message: `Verification queued for product ${productId} by ${requesterName}.`,
          category: 'inspection',
          severity: 'info',
          read: false,
          created_at: new Date().toISOString(),
        },
        ...prev,
      ]);
      appendAudit({
        activity: 'Requested Product Inspection',
        user_name: requesterName,
        user_role: 'shopkeeper',
        related_entity: 'Product',
        entity_id: productId,
        action_details: 'Queued batch for Customs Officer label verification.',
      });
    },
    [appendAudit]
  );

  const updateRule = useCallback(
    (id: string, patch: Partial<RegulatoryRule>) => {
      setRules((prev) => prev.map((r) => (r.id === id ? { ...r, ...patch } : r)));
      appendAudit({
        activity: 'Updated Regulatory Rule (Demo)',
        user_name: 'Dr. Vikramaditya Nair',
        user_role: 'admin',
        related_entity: 'RegulatoryRule',
        entity_id: id,
        action_details: `Updated configuration for ${id}.`,
      });
    },
    [appendAudit]
  );

  const updateUserStatus = useCallback(
    (id: string, status: AccountStatus) => {
      setUsers((prev) => prev.map((u) => (u.id === id ? { ...u, status } : u)));
      appendAudit({
        activity: 'Updated User Account Status',
        user_name: 'Dr. Vikramaditya Nair',
        user_role: 'admin',
        related_entity: 'User',
        entity_id: id,
        action_details: `Set account status to ${status}.`,
      });
    },
    [appendAudit]
  );

  const updateUserRole = useCallback(
    (id: string, role: UserRole) => {
      setUsers((prev) => prev.map((u) => (u.id === id ? { ...u, role } : u)));
      appendAudit({
        activity: 'Updated User Role',
        user_name: 'Dr. Vikramaditya Nair',
        user_role: 'admin',
        related_entity: 'User',
        entity_id: id,
        action_details: `Changed user role to ${role}.`,
      });
    },
    [appendAudit]
  );

  const markNotificationRead = useCallback((id: string) => {
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
  }, []);

  const markAllNotificationsRead = useCallback(() => {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }, []);

  return (
    <DemoStoreContext.Provider
      value={{
        products,
        inspections,
        rules,
        users,
        notifications,
        auditLogs,
        addProduct,
        updateProduct,
        deleteProduct,
        addInspection,
        requestInspectionForProduct,
        updateRule,
        updateUserStatus,
        updateUserRole,
        markNotificationRead,
        markAllNotificationsRead,
      }}
    >
      {children}
    </DemoStoreContext.Provider>
  );
};

export function useDemoStore(): DemoStoreContextValue {
  const ctx = useContext(DemoStoreContext);
  if (!ctx) {
    throw new Error('useDemoStore must be used inside DemoStoreProvider');
  }
  return ctx;
}
