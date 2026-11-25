import Reveal from './common/Reveal';
import styles from '../landing/landing.module.css';

function About () {
  return (
    <section id="about" className={styles.about}>
      <Reveal className="container" effect="fade-up">
        <div className={`row ${styles.aboutContainer}`}>

          <div className={`pe-lg-5 pe-sm-1 col-lg-6 ${styles.content} order-lg-1 order-2 text-justify`}>
            <h2 className={styles.title}>What it is all about</h2>
            <p>
            In the midst of life's myriad demands and distractions, it's easy to lose sight of our true north—the core values that anchor us and define our essence. However, when we take the time to align our goals with these foundational principles, we unlock a path to profound fulfillment and purpose.
            </p>
            <p>
            Yet, alignment isn't just about setting the right goals; it's also about living in accordance with our values in every facet of our lives. It's about making choices and taking actions that resonate with our core beliefs, even when faced with uncertainty or adversity. When we live authentically, guided by our values, we not only achieve our goals but also cultivate a profound sense of inner peace and fulfillment.
            </p>
            <p>
            So, as you navigate the complexities of life, let your values be your guiding star. Embrace the journey of aligning your goals with your deepest convictions, and may each step forward bring you closer to a life that is rich in purpose, passion, and authenticity.
            </p>
          </div>

          <Reveal className={`col-lg-6 ${styles.background} order-lg-2 order-1`} effect="fade-left" delay={100} />
        </div>

      </Reveal>
    </section>
  )
}

export default About;