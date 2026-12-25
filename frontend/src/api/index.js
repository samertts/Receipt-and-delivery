import client from './client'

const multipartConfig = { headers: { 'Content-Type': 'multipart/form-data' } }
export const authApi={login:d=>client.post('/auth/login',d),verifyMfaLogin:d=>client.post('/auth/mfa/verify-login',d),me:()=>client.get('/auth/me'),refresh:d=>client.post('/auth/refresh',d),logout:()=>client.post('/auth/logout'),changePassword:d=>client.post('/auth/change-password',d),mfaStatus:()=>client.get('/auth/mfa/status'),mfaEnrollStart:d=>client.post('/auth/mfa/enroll/start',d),mfaEnrollVerify:d=>client.post('/auth/mfa/enroll/verify',d),mfaRotateRecoveryCodes:d=>client.post('/auth/mfa/recovery-codes/rotate',d)}
export const transactionsApi={list:p=>client.get('/transactions',{params:p}),get:id=>client.get(`/transactions/${id}`),create:d=>client.post('/transactions',d),update:(id,d)=>client.put(`/transactions/${id}`,d),delete:id=>client.delete(`/transactions/${id}`)}
export const usersApi={list:p=>client.get('/users',{params:p}),get:id=>client.get(`/users/${id}`),create:d=>client.post('/users',d),update:(id,d)=>client.put(`/users/${id}`,d),analyzeImport:file=>{const form=new FormData();form.append('file',file);return client.post('/users/import/analysis',form,multipartConfig)},delete:id=>client.delete(`/users/${id}`)}
export const administrativeOrdersApi={
 listEmployee:id=>client.get(`/administrative-orders/employees/${id}`),
 listOrganization:id=>client.get(`/administrative-orders/organizations/${id}`),
 uploadEmployee:(id,data,file)=>{const form=new FormData();Object.entries(data).forEach(([key,value])=>{if(value!==''&&value!==null&&value!==undefined)form.append(key,value)});form.append('file',file);return client.post(`/administrative-orders/employees/${id}`,form,multipartConfig)},
 uploadOrganization:(id,data,file)=>{const form=new FormData();Object.entries(data).forEach(([key,value])=>{if(value!==''&&value!==null&&value!==undefined)form.append(key,value)});form.append('file',file);return client.post(`/administrative-orders/organizations/${id}`,form,multipartConfig)},
 download:id=>client.get(`/administrative-orders/documents/${id}/download`,{responseType:'blob'})
}
export const organizationsApi={list:p=>client.get('/organizations',{params:p}),get:id=>client.get(`/organizations/${id}`),create:d=>client.post('/organizations',d),update:(id,d)=>client.put(`/organizations/${id}`,d),uploadLogo:(id,file)=>{const form=new FormData();form.append('file',file);return client.post(`/organizations/${id}/logo`,form,multipartConfig)},logo:id=>client.get(`/organizations/${id}/logo`,{responseType:'blob'}),staffOptions:id=>client.get(`/organizations/${id}/staff-options`),delete:id=>client.delete(`/organizations/${id}`)}
export const blsApi={
 specimenTypes:()=>client.get('/bls/specimen-types'),
 createSpecimenType:d=>client.post('/bls/specimen-types',d),
 updateSpecimenTypeStatus:(id,d)=>client.patch(`/bls/specimen-types/${id}/status`,d),
 specimens:p=>client.get('/bls/specimens',{params:p||{}}),
 specimen:id=>client.get(`/bls/specimens/${id}`),
 specimenByBarcode:t=>client.get(`/bls/specimens/by-barcode/${encodeURIComponent(t)}`),
 specimenLabel:id=>client.get(`/bls/specimens/${id}/label.pdf`,{responseType:'blob'}),
 createSpecimen:d=>client.post('/bls/specimens',d),
 shipments:p=>client.get('/bls/shipments',{params:p||{}}),
 shipmentReceipt:(id,paperSize='a5')=>client.get(`/bls/shipments/${id}/receipt.pdf`,{params:{paper_size:paperSize},responseType:'blob'}),
 createShipment:d=>client.post('/bls/shipments',d),
 receiveShipment:(id,d)=>client.post(`/bls/shipments/${id}/receive`,d),
 decideSpecimen:(id,d)=>client.post(`/bls/specimens/${id}/decision`,d),
 recoverSpecimen:(id,d)=>client.post(`/bls/specimens/${id}/recover`,d),
 routes:()=>client.get('/bls/routes'),
 reportSummary:p=>client.get('/bls/reports/summary',{params:p||{}}),
 createRoute:d=>client.post('/bls/routes',d),
 deactivateRoute:id=>client.post(`/bls/routes/${id}/deactivate`),
 formTemplates:p=>client.get('/bls/form-templates',{params:p||{}}),
 createFormTemplate:d=>client.post('/bls/form-templates',d),
 publishFormTemplate:id=>client.post(`/bls/form-templates/${id}/publish`),
 retireFormTemplate:id=>client.post(`/bls/form-templates/${id}/retire`),
 formSubmissions:p=>client.get('/bls/form-submissions',{params:p||{}}),
 submitForm:d=>client.post('/bls/form-submissions',d)
}
export const auditLogsApi={list:p=>client.get('/audit-logs',{params:p})}
export const dashboardApi={summary:p=>client.get('/dashboard/summary',{params:p||{}})}
export const reportsApi={summary:p=>client.get('/reports/summary',{params:p||{}}),exportExcel:p=>client.get('/reports/transactions.xlsx',{params:p,responseType:'blob'}),exportPdf:p=>client.get('/reports/transactions.pdf',{params:p,responseType:'blob'})}
export const healthApi={check:()=>client.get('/health')}
