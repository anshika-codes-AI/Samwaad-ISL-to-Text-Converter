export const exportTranscript = ({
  transcript,
  totalSigns,
  avgConfidence
}) => {
  if (!transcript || transcript.length === 0) {
    alert("No transcript to export.");
    return;
  }

  const content = `
SAMWAAD SESSION

Transcript:
${transcript.join(" ")}

Date:
${new Date().toLocaleString()}

Total Signs:
${totalSigns}

Average Confidence:
${avgConfidence}%
`;

  const blob = new Blob([content], {
    type: "text/plain"
  });

  const url = URL.createObjectURL(blob);

  const link = document.createElement("a");
  link.href = url;
  link.download = "samwaad_session.txt";

  document.body.appendChild(link);
  link.click();

  document.body.removeChild(link);
  URL.revokeObjectURL(url);
};