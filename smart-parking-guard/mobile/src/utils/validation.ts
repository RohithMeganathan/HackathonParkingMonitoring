export const isValidEmail = (value: string): boolean =>
  /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value.trim());

export const isNonEmpty = (value: string): boolean => value.trim().length > 0;

// Loose Indian plate pattern used for UX hinting only — the backend OCR/ANPR
// pipeline remains the source of truth for validity.
export const isPlausiblePlate = (value: string): boolean =>
  /^[A-Z]{2}[0-9]{1,2}[A-Z]{0,3}[0-9]{1,4}$/.test(value.trim().toUpperCase());

export interface FieldError {
  field: string;
  message: string;
}

export const validateLogin = (email: string, password: string): FieldError[] => {
  const errors: FieldError[] = [];
  if (!isNonEmpty(email)) errors.push({ field: 'email', message: 'Email is required' });
  else if (!isValidEmail(email)) errors.push({ field: 'email', message: 'Enter a valid email address' });

  if (!isNonEmpty(password)) errors.push({ field: 'password', message: 'Password is required' });
  else if (password.length < 6) errors.push({ field: 'password', message: 'Password must be at least 6 characters' });

  return errors;
};

export const validateVehicleForm = (input: {
  plateNumber: string;
  ownerName: string;
  employeeId: string;
  department: string;
}): FieldError[] => {
  const errors: FieldError[] = [];
  if (!isNonEmpty(input.plateNumber)) errors.push({ field: 'plateNumber', message: 'Plate number is required' });
  if (!isNonEmpty(input.ownerName)) errors.push({ field: 'ownerName', message: 'Owner name is required' });
  if (!isNonEmpty(input.employeeId)) errors.push({ field: 'employeeId', message: 'Employee ID is required' });
  if (!isNonEmpty(input.department)) errors.push({ field: 'department', message: 'Department is required' });
  return errors;
};
