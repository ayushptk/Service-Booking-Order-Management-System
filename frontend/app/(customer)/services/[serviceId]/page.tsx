export default async function ServiceDetailsPage({ params }: PageProps<"/services/[serviceId]">) { const { serviceId } = await params; return <p>Service detail: {serviceId}</p>; }
