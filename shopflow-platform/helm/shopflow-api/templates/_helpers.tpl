{{- define "shopflow.name" -}}
{{- .Chart.Name | trunc 63 | trimSuffix "-" -}}
{{- end -}}

{{- define "shopflow.labels" -}}
app.kubernetes.io/name: {{ include "shopflow.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
app.kubernetes.io/version: {{ .Values.image.tag | default .Chart.AppVersion | quote }}
app.kubernetes.io/managed-by: {{ .Release.Service }}
helm.sh/chart: {{ .Chart.Name }}-{{ .Chart.Version }}
{{- end -}}

{{- define "shopflow.selectorLabels" -}}
app.kubernetes.io/name: {{ include "shopflow.name" . }}
app.kubernetes.io/instance: {{ .Release.Name }}
{{- end -}}
