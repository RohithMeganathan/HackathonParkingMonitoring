import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { vehicleApi, VehicleListParams } from '@api/vehicleApi';
import { VehicleFormInput } from '@types/vehicle';

export const useVehicles = (params?: VehicleListParams) =>
  useQuery({
    queryKey: ['vehicles', params],
    queryFn: () => vehicleApi.list(params),
  });

export const useVehicle = (id: string | undefined) =>
  useQuery({
    queryKey: ['vehicle', id],
    queryFn: () => vehicleApi.getById(id as string),
    enabled: !!id,
  });

export const useVehicleHistory = (id: string | undefined) =>
  useQuery({
    queryKey: ['vehicle-history', id],
    queryFn: () => vehicleApi.getHistory(id as string),
    enabled: !!id,
  });

export const useVehicleMutations = () => {
  const queryClient = useQueryClient();

  const invalidateAll = (id?: string) => {
    queryClient.invalidateQueries({ queryKey: ['vehicles'] });
    if (id) {
      queryClient.invalidateQueries({ queryKey: ['vehicle', id] });
      queryClient.invalidateQueries({ queryKey: ['vehicle-history', id] });
    }
  };

  const create = useMutation({
    mutationFn: (payload: VehicleFormInput) => vehicleApi.create(payload),
    onSuccess: () => invalidateAll(),
  });

  const update = useMutation({
    mutationFn: ({ id, payload }: { id: string; payload: Partial<VehicleFormInput> }) =>
      vehicleApi.update(id, payload),
    onSuccess: (_data, vars) => invalidateAll(vars.id),
  });

  const authorize = useMutation({
    mutationFn: (id: string) => vehicleApi.authorize(id),
    onSuccess: (_data, id) => invalidateAll(id),
  });

  const deauthorize = useMutation({
    mutationFn: (id: string) => vehicleApi.deauthorize(id),
    onSuccess: (_data, id) => invalidateAll(id),
  });

  const remove = useMutation({
    mutationFn: (id: string) => vehicleApi.remove(id),
    onSuccess: (_data, id) => invalidateAll(id),
  });

  return { create, update, authorize, deauthorize, remove };
};
