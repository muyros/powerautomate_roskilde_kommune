interface Props {
  message?: string;
}

function Loading({ message = "Loading data..." }: Props) {
  return (
    <div className="loading-container">
      <div className="spinner" />
      <div>{message}</div>
    </div>
  );
}

export default Loading;
