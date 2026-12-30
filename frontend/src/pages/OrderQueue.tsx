import { Link } from 'react-router-dom';
import { useService } from '../hooks/useService';
import { OrderActions, ServiceStatus, TicketTime, TicketTimers } from '../components/ServiceControls';

const columns = [['pending', 'Waiting'], ['making', 'Making'], ['ready', 'Ready to serve']] as const;

export default function OrderQueue() {
  const service = useService();
  const { orders } = service;
  return (
    <div className="queue-page">
      <header className="service-heading">
        <div>
          <span className="bar-label">Service · {orders.length} open</span>
          <h1>Order queue</h1>
        </div>
        <Link className="bar-btn primary" to="/bartender">Bartender →</Link>
      </header>
      <ServiceStatus service={service} />
      {orders.length > 0 && <div className="queue-board">
        {columns.map(([status, label]) => {
          const items = orders.filter(o => o.status === status);
          return <section key={status} className={'lane ' + status} aria-label={label}>
            <h2>{label}<span>{items.length}</span></h2>
            {!items.length && <p className="empty-lane">No tickets</p>}
            {items.map(order =>
              <article className="order-card" key={order.id}>
                <Link to={'/bartender?ticket=' + order.id} className="ticket-link">
                  <div className="ticket-line"><span className="bar-label">#{order.id} · {order.guest_name}</span>
                    <TicketTime service={service} order={order} /></div>
                  <h3>{order.recipe_name} <span aria-hidden="true">›</span></h3>
                  {order.notes && <p className="guest-note">{order.notes}</p>}
                  <TicketTimers service={service} order={order} />
                </Link>
                <OrderActions service={service} order={order} key={order.status} />
              </article>)}
          </section>;
        })}
      </div>}
    </div>
  );
}
